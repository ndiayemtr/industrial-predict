"""Synthetic ACL checks and in-memory CRUD only; never connects to DEV."""
from hashlib import sha256
from unittest.mock import Mock
import re

import pytest
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

import manage
import company_acl_fix as plan
from app.models.company import Company
from app.schemas.company import CompanyCreate, CompanyUpdate
from app.services.company_service import CompanyService

REAL_CONNECT = Engine.connect


@pytest.fixture(autouse=True)
def no_live_sql(monkeypatch):
    for name in ('psycopg.connect', 'psycopg.Connection.connect', 'sqlalchemy.engine.Engine.connect',
                 'socket.create_connection', 'socket.socket.connect', 'socket.getaddrinfo'):
        monkeypatch.setattr(name, Mock(side_effect=AssertionError('No real database/network allowed')))


def connection(*, global_update=False, updates=manage.COMPANY_UPDATE_COLUMNS, delegated=(),
               missing_table=None, unsafe=None, columns=manage.COMPANY_COLUMNS):
    c = Mock()
    def execute(statement, params=None):
        sql, params = str(statement), params or {}
        result = Mock()
        if 'has_column_privilege' in sql:
            result.mappings.return_value.all.return_value = [dict(attname=n, allowed=n in updates, delegated=n in delegated) for n in columns]
        elif 'has_table_privilege' in sql and 'privilege' in params:
            table, privilege = params['table'].split('.')[-1], params['privilege']
            allowed = privilege in ('SELECT','INSERT','UPDATE','DELETE')
            if table == 'companies' and privilege == 'UPDATE': allowed = global_update
            if missing_table == (table, privilege): allowed = False
            if unsafe == ('extra', table, privilege): allowed = True
            result.scalar_one.return_value = allowed
        elif 'has_schema_privilege' in sql:
            result.scalar_one.return_value = unsafe == 'schema_create'
        elif "'CREATE'" in sql:
            result.scalar_one.return_value = unsafe == 'database_create'
        elif "'TEMP'" in sql:
            result.scalar_one.return_value = unsafe == 'temporary_tables'
        elif "alembic_version" in sql:
            result.scalar_one.return_value = unsafe == 'alembic_update'
        elif 'tableowner=current_user' in sql:
            result.scalar_one.return_value = 1 if unsafe == 'owns_business_tables' else 0
        elif 'pg_auth_members' in sql:
            result.scalar_one.return_value = 1 if unsafe == 'role_memberships' else 0
        else:
            raise AssertionError('Unexpected read in ACL guard: ' + sql)
        return result
    c.execute.side_effect = execute
    return c


@pytest.mark.parametrize('legacy', [True, False])
def test_historical_control_accepts_legacy_and_exact_reduced_profile(legacy):
    proof = manage.inspect_runtime_rights(connection(global_update=legacy), {'sequence_usage_only': True})
    assert proof['crud_all_tables'] is True
    assert proof['companies_update_scope'] == ('table' if legacy else 'columns')
    assert not any(proof[k] for k in ('extra_table_privileges','schema_create','database_create',
        'temporary_tables','alembic_update','owns_business_tables','role_memberships'))


@pytest.mark.parametrize('column', ['id', 'created_at'])
def test_reduced_profile_refuses_update_on_immutable_columns(column):
    with pytest.raises(ValueError, match='companies column UPDATE'):
        manage.inspect_runtime_rights(connection(updates=(*manage.COMPANY_UPDATE_COLUMNS,column)), {'sequence_usage_only': True})


@pytest.mark.parametrize('column', manage.COMPANY_UPDATE_COLUMNS)
def test_each_required_update_column_is_mandatory(column):
    with pytest.raises(ValueError):
        manage.inspect_runtime_rights(connection(updates=tuple(n for n in manage.COMPANY_UPDATE_COLUMNS if n != column)), {'sequence_usage_only': True})


@pytest.mark.parametrize('column', manage.COMPANY_COLUMNS)
def test_reduced_profile_refuses_delegation(column):
    with pytest.raises(ValueError):
        manage.inspect_runtime_rights(connection(delegated=(column,)), {'sequence_usage_only': True})


@pytest.mark.parametrize('missing', [('companies','SELECT'),('companies','INSERT'),('companies','DELETE'),('sites','UPDATE')])
def test_other_required_crud_rights_are_not_relaxed(missing):
    with pytest.raises(ValueError, match='Unexpected runtime privileges'):
        manage.inspect_runtime_rights(connection(missing_table=missing), {'sequence_usage_only': True})


@pytest.mark.parametrize('unsafe', ['schema_create','database_create','temporary_tables','alembic_update',
    'owns_business_tables','role_memberships',('extra','companies','TRUNCATE'),('extra','sites','TRIGGER'),('extra','sensors','REFERENCES')])
def test_other_historical_rejections_are_preserved(unsafe):
    with pytest.raises(ValueError):
        manage.inspect_runtime_rights(connection(unsafe=unsafe), {'sequence_usage_only': True})


def test_sequence_and_schema_drift_still_fail():
    with pytest.raises(ValueError):
        manage.inspect_runtime_rights(connection(), {'sequence_usage_only': False})
    with pytest.raises(ValueError):
        manage.inspect_runtime_rights(connection(columns=(*manage.COMPANY_COLUMNS,'extra')), {'sequence_usage_only': True})


def test_review_only_two_acl_mutations_with_pinned_identity_and_preservation():
    sql = plan.review_sql(manage.b2b.policy()['destination'])
    assert sql.startswith('-- AUTH-PERM-02-ACL-FIX') and sql.endswith('ROLLBACK;\n') and 'COMMIT;' not in sql
    mutations = [line.strip() for line in sql.splitlines() if line.strip().startswith(('REVOKE ', 'GRANT '))]
    assert mutations == ['REVOKE UPDATE ON TABLE public.companies FROM ui47_app;',
        'GRANT UPDATE (name, code, description, updated_at) ON TABLE public.companies TO ui47_app;']
    assert sql.count(plan.acl_snapshot_sql()) == 2
    assert 'before_other_acl IS DISTINCT FROM after_other_acl' in sql
    assert "('SELECT'),('INSERT'),('DELETE')" in sql
    assert all(token in sql for token in ('pg_control_system()', 'pg_catalog.pg_database', 'app.development_instance_id',
        'pg_stat_ssl', 'ui47_migrator', 'mvp_0001_local_auth'))
    assert str(manage.b2b.policy()['destination']['database_oid']) in sql
    assert not any(line.strip().startswith(('ALTER ', 'INSERT ', 'DELETE ', 'UPDATE ', 'CREATE ')) for line in sql.splitlines())
    assert 'companies:update' not in sql


def test_review_artifact_matches_generator_and_hash():
    artifact = manage.REPO / 'backend/auth_mvp_migrations/companies_acl_fix.review.sql'
    payload = artifact.read_bytes()
    assert payload == plan.review_sql(manage.b2b.policy()['destination']).encode('utf-8')
    assert artifact.with_suffix('.sql.sha256').read_text().split()[0] == sha256(payload).hexdigest()


def test_real_company_crud_uses_only_four_update_columns(monkeypatch):
    monkeypatch.setattr(Engine, 'connect', REAL_CONNECT)
    engine = create_engine('sqlite://')
    # Empty parent relationships remain loaded: delete does not need child tables.
    Company.__table__.create(engine)
    observed = set()
    @event.listens_for(engine, 'before_cursor_execute')
    def update_boundary(conn, cursor, statement, parameters, context, executemany):
        match = re.match(r'UPDATE companies SET (.*?) WHERE ', statement, re.I | re.S)
        if match:
            fields = {part.split('=')[0].strip().strip('"') for part in match[1].split(',')}
            if not fields <= set(manage.COMPANY_UPDATE_COLUMNS):
                raise PermissionError('Simulated PostgreSQL column UPDATE boundary')
            observed.update(fields)
    try:
        with Session(engine, expire_on_commit=False) as db:
            service = CompanyService(db)
            company = service.create(CompanyCreate(name='Original', code='C1'))
            created_at = company.created_at
            service.update(company, CompanyUpdate(name='Changed', code='C2', description='Updated'))
            assert company.name == 'Changed' and company.code == 'C2' and company.created_at == created_at
            assert observed == set(manage.COMPANY_UPDATE_COLUMNS)
            other = service.create(CompanyCreate(name='Other', code='OTHER'))
            with pytest.raises(ValueError): service.update(company, CompanyUpdate(code='OTHER'))
            db.rollback()
            for field in ('id', 'created_at'):
                with pytest.raises(PermissionError):
                    db.execute(text(f'UPDATE companies SET {field}={field} WHERE id=:id'), {'id': company.id})
                db.rollback()
            # Tell the ORM that this standalone fixture has no children.
            from sqlalchemy.orm.attributes import set_committed_value
            set_committed_value(other, 'sites', [])
            service.delete(other)
            assert service.get_by_id(other.id) is None
            assert service.get_paginated(page=1, page_size=20).total == 1
    finally:
        engine.dispose()
