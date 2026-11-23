"""Native locking/session contracts with synthetic SQL, bootstrap in-memory only."""
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, event, select, text, func, BigInteger, UniqueConstraint
from sqlalchemy.dialects import postgresql
from unittest.mock import Mock
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import TextClause

from app import auth_mvp as policy
from app.local_auth import hash_password, verify_password, LOCAL_ISSUER
from app.models.company import Company
from app.models.professional_account import LocalUserRecord, ExternalIdentityRecord, MembershipRecord, MembershipPermissionRecord
from app.models.local_credential import LocalCredentialRecord
from core.test_local_auth import case, LocalSession, authenticate


class NativeSession(LocalSession):
    """Interpret native statements using the existing synthetic row/lock harness."""
    def execute(self, statement, params=None):
        if isinstance(statement, TextClause):
            sql = str(statement)
            translated = None
            if 'FROM public.local_users WHERE id=:user_id FOR UPDATE' in sql:
                translated = 'SELECT state FROM b2b_lock.lock_user_v1(:user_id)'
            elif 'FROM public.external_identities' in sql and 'FOR SHARE' in sql:
                assert 'user_id=:user_id' in sql and 'id=:external_id' in sql
                assert 'issuer=:issuer AND subject=:subject' in sql
                translated = 'SELECT id,issuer,subject FROM b2b_lock.lock_external_identity_v1(:user_id)'
            elif 'FROM public.company_memberships' in sql and 'FOR SHARE' in sql:
                assert 'WHERE user_id=:user_id ORDER BY id FOR SHARE' in sql
                translated = 'SELECT id,user_id,company_id,state,role FROM b2b_lock.lock_memberships_v1(:user_id)'
            elif 'FROM public.membership_permissions p' in sql:
                assert 'm.user_id=:user_id AND m.id=:membership_id' in sql
                assert 'ORDER BY p.permission FOR SHARE OF p' in sql
                translated = 'SELECT permission,role FROM b2b_lock.lock_membership_permissions_v1(:user_id)'
            if translated:
                self.h.native_queries.append((sql, dict(params)))
                return super().execute(text(translated), params)
            assert 'b2b_lock.' not in sql
        return super().execute(statement, params)


@pytest.fixture
def native(case):
    case.h.native_queries = []
    case.h.runtime._factory = lambda: NativeSession(case.h)
    case.runtime.sessions._locking = 'postgresql'
    return case


def test_native_login_session_company_isolation_and_logout(native):
    for user in (1, 2):
        response = authenticate(native, user)
        assert response.status_code == 200
        token = response.json()['session_token']
        me = native.request('GET', '/api/v1/auth/me', token=token)
        assert me.status_code == 200
        assert [r['companyId'] for r in me.json()['companies']] == [100 + user]
        from app.core.authorization import Permission
        from app.application_session_store import session_reference
        caller = native.runtime.current_caller(reference=session_reference(token), now=native.h.now)
        assert native.runtime._allowed(caller, 100 + user, (Permission.ASSETS_READ,))
        assert not native.runtime._allowed(caller, 103 - user, (Permission.ASSETS_READ,))
        from app.core.caller_session import CallerForbidden
        with pytest.raises(CallerForbidden):
            with native.runtime.authorized_company_dashboard(reference=session_reference(token), company_id=103 - user):
                pytest.fail('Foreign Dashboard must never reach a business read')
        assert native.request('POST', '/api/v1/auth/logout', token=token).status_code == 204
        assert native.request('GET', '/api/v1/auth/me', token=token).status_code == 401
    assert len(native.h.native_queries) > 4
    assert native.h.events.index('lock:local_users') < native.h.events.index('verify:credential')
    assert native.h.events.index('verify:credential') < native.h.events.index('insert')


@pytest.mark.parametrize('fault', ['password', 'no_membership', 'inactive', 'suspended', 'no_permission'])
def test_native_admission_refuses_without_issuing_session(native, fault):
    options = {}
    if fault == 'password': options['password'] = 'deliberately-wrong-password'
    elif fault == 'no_membership': native.h.memberships.clear()
    elif fault == 'inactive':
        for row in native.h.memberships: row['state'] = 'inactive'
    elif fault == 'suspended': native.h.users[0]['state'] = 'suspended'
    else: native.h.permissions.clear()
    assert authenticate(native, **options).status_code == 401
    assert not native.h.rows


@pytest.fixture
def accounts():
    # Isolated in-memory unit fixture, never a new PostgreSQL base/environment.
    engine = create_engine('sqlite://', echo=False, hide_parameters=True)
    @event.listens_for(engine, 'connect')
    def sqlite_functions(connection, record):
        connection.create_function('octet_length', 1, lambda value: len(value.encode()))
        connection.execute('PRAGMA foreign_keys=ON')
    tables = [Company.__table__, LocalUserRecord.__table__, ExternalIdentityRecord.__table__,
              MembershipRecord.__table__, MembershipPermissionRecord.__table__, LocalCredentialRecord.__table__]
    Company.metadata.create_all(engine, tables=tables)
    with Session(engine) as db, db.begin():
        db.add_all([Company(id=1, name='First', code='FIRST'), Company(id=2, name='Second', code='SECOND')])
    yield engine
    engine.dispose()


def test_bootstrap_explicit_identity_permissions_and_argon2_without_plaintext(accounts, capsys):
    password = 'a-long-administrative-password'
    encoded = hash_password(password)
    with Session(accounts) as db, db.begin():
        first = policy.provision(db, email=' Admin@Example.invalid ', password_hash=encoded,
                                 company_id=1, role='company_admin',
                                 permissions=['companies:read', 'assets:read', 'measurements:read', 'memberships:manage'])
        second = policy.provision(db, email='reader@example.invalid', password_hash=hash_password(password),
                                  company_id=2, role='reader', permissions=['companies:read', 'assets:read', 'measurements:read'])
    with Session(accounts) as db:
        users = db.scalars(select(LocalUserRecord)).all()
        assert len(users) == 2 and all(u.state == 'active' for u in users)
        credentials = db.scalars(select(LocalCredentialRecord)).all()
        assert credentials[0].email == 'admin@example.invalid'
        assert credentials[0].password_hash != credentials[1].password_hash
        assert all(verify_password(c.password_hash, password) for c in credentials)
        identities = db.scalars(select(ExternalIdentityRecord)).all()
        assert all(i.issuer == LOCAL_ISSUER for i in identities)
        assert {i.subject for i in identities} == {str(c.credential_id) for c in credentials}
        assert first['company_id'] == 1 and second['company_id'] == 2
        assert db.scalar(select(func.count()).select_from(MembershipPermissionRecord)) == 7
    assert password not in str(capsys.readouterr())


def test_failed_bootstrap_rolls_back_all_account_changes(accounts):
    encoded = hash_password('long-enough-bootstrap-password')
    with pytest.raises(ValueError):
        with Session(accounts) as db, db.begin():
            policy.provision(db, email='same@example.invalid', password_hash=encoded,
                             company_id=1, role='company_admin', permissions=['companies:read'])
            policy.provision(db, email='same@example.invalid', password_hash=encoded,
                             company_id=2, role='reader', permissions=['companies:read'])
    with Session(accounts) as db:
        assert db.scalar(select(func.count()).select_from(LocalUserRecord)) == 0
        assert db.scalar(select(func.count()).select_from(Company)) == 2


def test_bootstrap_new_company_only_when_explicit(accounts):
    encoded = hash_password('long-enough-bootstrap-password')
    with Session(accounts) as db, db.begin():
        result = policy.provision(db, email='new@example.invalid', password_hash=encoded,
            company_name='Explicit company', company_code='EXPLICIT', role='company_admin',
            permissions=['companies:read'])
        assert db.get(Company, result['company_id']).code == 'EXPLICIT'
    with pytest.raises(ValueError):
        with Session(accounts) as db, db.begin():
            policy.provision(db, email='other@example.invalid', password_hash=encoded,
                company_id=1, company_name='Ambiguous', company_code='BAD', role='reader', permissions=['companies:read'])


@pytest.mark.parametrize('fault', [None, 'column_type', 'foreign_key', 'unique', 'owner'])
def test_schema_guard_refuses_incompatible_auth_tables(monkeypatch, fault):
    monkeypatch.setattr(policy, 'check_identifier_protection', Mock())
    tables = {t.name: t for t in policy.TABLES}
    inspector = Mock()
    def columns(name, **kwargs):
        result = [dict(name=c.name, nullable=c.nullable, type=c.type) for c in tables[name].columns]
        if fault == 'column_type' and name == 'local_users': result[0]['type'] = BigInteger()
        return result
    inspector.get_columns.side_effect = columns
    inspector.get_pk_constraint.side_effect = lambda name, **kw: {'constrained_columns': [c.name for c in tables[name].primary_key.columns]}
    def foreign(name, **kwargs):
        if fault == 'foreign_key' and name == 'external_identities': return []
        return [dict(constrained_columns=[e.parent.name for e in fk.elements],
                     referred_columns=[e.column.name for e in fk.elements], referred_schema='public',
                     referred_table=list(fk.elements)[0].column.table.name, options={'ondelete': 'RESTRICT'})
                for fk in tables[name].foreign_key_constraints]
    inspector.get_foreign_keys.side_effect = foreign
    inspector.get_unique_constraints.side_effect = lambda name, **kw: ([] if fault == 'unique' else
        [dict(column_names=[c.name for c in u.columns]) for u in tables[name].constraints if isinstance(u, UniqueConstraint)])
    monkeypatch.setattr(policy, 'inspect', lambda _: inspector)
    connection = Mock(dialect=postgresql.dialect())
    connection.execute.return_value.scalar_one.return_value = fault != 'owner'
    if fault is None: policy.check_schema(connection)
    else:
        with pytest.raises(ValueError): policy.check_schema(connection)


@pytest.mark.parametrize('fault', [None, 'role', 'table_write', 'credential_write', 'delegation', 'public', 'missing_lock_right'])
def test_rights_guard_preserves_exact_native_privilege_boundary(fault):
    connection = Mock()
    connection.exec_driver_sql.return_value.scalar_one.return_value = fault != 'role'
    def execute(statement, params):
        sql = str(statement)
        table = params['name'].split('.')[-1]
        rights = policy.RIGHTS[table]
        result = Mock()
        if 'has_table_privilege' in sql:
            rows = [dict(privilege=p, allowed=p == 'DELETE' and 'DELETE' in rights, delegated=False)
                    for p in ('SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER','MAINTAIN')]
            if fault == 'table_write': rows[2]['allowed'] = True
        elif 'has_column_privilege' in sql:
            columns = next(t for t in policy.TABLES if t.name == table).columns
            rows = [dict(attname=c.name, privilege=p, allowed=c.name in rights.get(p,()), delegated=False)
                    for c in columns for p in ('SELECT','INSERT','UPDATE','REFERENCES')]
            if fault == 'credential_write' and table == 'local_credentials':
                next(r for r in rows if r['attname']=='password_hash' and r['privilege']=='UPDATE')['allowed'] = True
            if fault == 'delegation': rows[0]['delegated'] = True
            if fault == 'missing_lock_right' and table == 'local_users':
                next(r for r in rows if r['attname']=='id' and r['privilege']=='UPDATE')['allowed'] = False
        else:
            result.scalar_one.return_value = 1 if fault == 'public' else 0
            return result
        result.mappings.return_value = rows
        return result
    connection.execute.side_effect = execute
    if fault is None: policy.check_rights(connection)
    else:
        with pytest.raises(ValueError): policy.check_rights(connection)


@pytest.mark.parametrize('fault', [None, 'disabled', 'not_always', 'wrong_column', 'wrong_function_body',
                                 'security_definer', 'function_owner', 'wrong_trigger_type'])
def test_identifier_immutability_guard_refuses_any_incompatible_protection(fault):
    connection = Mock()
    def execute(statement, params):
        result = Mock()
        if 'FROM pg_catalog.pg_proc p' in str(statement):
            row = dict(owner='ui47_migrator', prosecdef=False, prosrc=policy.IDENTIFIER_BODY,
                       proconfig=['search_path=pg_catalog, pg_temp'], lanname='plpgsql', trigger_result=True)
            if fault == 'wrong_function_body': row['prosrc'] = 'BEGIN RETURN NEW; END;'
            elif fault == 'security_definer': row['prosecdef'] = True
            elif fault == 'function_owner': row['owner'] = 'ui47_app'
        else:
            column = params['column']
            row = dict(tgenabled='A', tgtype=19, tgisinternal=False,
                       args=(column+'\0').encode().hex(), attributes='1', attnum=1)
            if fault == 'disabled': row['tgenabled'] = 'D'
            elif fault == 'not_always': row['tgenabled'] = 'O'
            elif fault == 'wrong_column': row['attributes'] = '2'
            elif fault == 'wrong_trigger_type': row['tgtype'] = 17
        result.mappings.return_value.one.return_value = row
        return result
    connection.execute.side_effect = execute
    if fault is None: policy.check_identifier_protection(connection)
    else:
        with pytest.raises(ValueError): policy.check_identifier_protection(connection)
