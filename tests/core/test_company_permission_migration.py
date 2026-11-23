"""Offline Alembic rendering and ORM policy checks; no real SQL is executed."""
from hashlib import sha256
from pathlib import Path
from unittest.mock import Mock
import ast
import runpy

import pytest
from sqlalchemy import CheckConstraint, create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.engine import Engine

from app import company_permission_plan as plan
from app.core.authorization import Permission, Role, _role_permissions
from app.models.professional_account import MembershipPermissionRecord

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / 'backend/auth_mvp_migrations/versions/perm_0001_companies_update.py'
REAL_CONNECT = Engine.connect


@pytest.fixture(autouse=True)
def no_external_sql(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Real SQL/network execution forbidden')
    monkeypatch.setattr(Engine, 'connect', forbidden)
    for name in ('psycopg.connect', 'psycopg.Connection.connect', 'socket.create_connection',
                 'socket.socket.connect', 'socket.socket.connect_ex', 'socket.getaddrinfo'):
        monkeypatch.setattr(name, forbidden)


def test_offline_artifact_is_deterministic_and_stops_with_rollback():
    sql = plan.review_sql()
    assert sql == plan.review_sql()
    assert sql.startswith('BEGIN;') and sql.endswith('ROLLBACK;\n') and 'COMMIT;' not in sql
    assert f'{plan.SOURCE_REVISION} -> {plan.REVISION}' in sql
    assert sql.count('DROP CONSTRAINT') == sql.count('ADD CONSTRAINT') == 1
    assert f'CHECK ({plan.NEW_CHECK})' in sql
    assert f"UPDATE public.alembic_version SET version_num='{plan.REVISION}' WHERE public.alembic_version.version_num = '{plan.SOURCE_REVISION}'" in sql
    assert sql.index("SET version_num=") < sql.index('DO $auth_perm_post$') < sql.index('ROLLBACK;')
    assert not any(token in sql for token in ('CREATE TABLE', 'CREATE ROLE', 'CREATE DATABASE',
        'INSERT INTO', 'DELETE FROM', 'REVOKE ', 'GRANT ALL', 'GRANT UPDATE ON', 'GRANT SELECT ON'))


def test_only_missing_exact_company_column_grants_are_emitted():
    sql = plan.missing_grants_sql()
    assert sql.count('GRANT ') == 10
    for privilege, columns in (('SELECT', plan.READ_COLUMNS), ('UPDATE', plan.UPDATE_COLUMNS)):
        for column in columns:
            assert f"IF NOT has_column_privilege('ui47_app','public.companies','{column}','{privilege}') THEN\n      GRANT {privilege} ({column}) ON TABLE public.companies TO ui47_app;" in sql
    assert 'WITH GRANT OPTION' not in sql
    assert 'membership' not in sql and 'session' not in sql
    for column in ('id', 'created_at'):
        assert f'GRANT UPDATE ({column})' not in sql


def test_pre_and_post_checks_refuse_broad_privileges_and_wrong_revision():
    before, after = plan.precondition_sql(), plan.postcondition_sql()
    assert plan.SOURCE_REVISION in before and plan.REVISION in after
    assert 'convalidated' in before and 'convalidated' in after
    assert "a.attname NOT IN ('name','code','description','updated_at')" in before
    assert 'AUTH_PERM_EXISTING_ACL_TOO_WIDE_SEPARATE_APPROVAL_REQUIRED' in after
    assert 'bool_and((' in after and 'IS NOT DISTINCT FROM' in after
    assert "''companies:create''" in after and "''unknown:permission''" in after
    assert 'rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls' in after
    assert "current_user <> 'ui47_migrator'" in before
    assert "current_database() <> 'industrial_predict_dev'" in before


def test_orm_and_revision_allow_exactly_one_additional_grant():
    check = next(c for c in MembershipPermissionRecord.__table__.constraints if c.name == plan.CHECK_NAME)
    assert isinstance(check, CheckConstraint) and str(check.sqltext) == plan.NEW_CHECK
    assert plan.NEW_CHECK.replace(", 'companies:update'", '') == plan.OLD_CHECK
    assert 'companies:create' not in plan.NEW_CHECK
    assert Permission.COMPANIES_UPDATE in _role_permissions(Role.COMPANY_ADMIN)
    assert all(Permission.COMPANIES_UPDATE not in _role_permissions(r) for r in (Role.READER, Role.TECHNICIAN))
    assert all(Permission.COMPANIES_CREATE not in _role_permissions(r) for r in Role)
    tree = ast.parse(MIGRATION.read_text(encoding='utf-8'))
    constants = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)}
    assert constants['revision'] == plan.REVISION and constants['down_revision'] == plan.SOURCE_REVISION


def test_closed_check_matrix_in_memory_without_postgresql(monkeypatch):
    # This is SQLite, never SQL against a real server. Exercise the CHECK itself.
    monkeypatch.setattr(Engine, 'connect', REAL_CONNECT)
    engine = create_engine('sqlite://')
    with engine.begin() as db:
        db.execute(text('CREATE TABLE test_grants(role TEXT NOT NULL, permission TEXT NOT NULL, CHECK (' + plan.NEW_CHECK + '))'))
        for role in ('reader', 'technician', 'company_admin', 'platform_admin'):
            for permission in [p.value for p in Permission] + ['unknown:permission']:
                allowed = (role in ('reader', 'technician', 'company_admin') and permission in (
                    'companies:read', 'assets:read', 'measurements:read', 'predictions:read')
                    or role in ('technician', 'company_admin') and permission == 'maintenance:write'
                    or role == 'company_admin' and permission in ('memberships:manage', 'predictions:analyze', 'companies:update'))
                if allowed:
                    db.execute(text('INSERT INTO test_grants VALUES (:role,:permission)'), dict(role=role, permission=permission))
                else:
                    with pytest.raises(IntegrityError):
                        db.execute(text('INSERT INTO test_grants VALUES (:role,:permission)'), dict(role=role, permission=permission))
    engine.dispose()


def test_migration_refuses_implicit_authority_and_automatic_downgrade(monkeypatch):
    from alembic import op
    migration = runpy.run_path(str(MIGRATION))
    monkeypatch.setattr(op, 'get_context', Mock(return_value=Mock(config=Mock(attributes={}))))
    monkeypatch.setattr(op, 'execute', Mock(side_effect=AssertionError('Must refuse before SQL')))
    with pytest.raises(RuntimeError, match='EXPLICIT_REVIEW_AUTHORITY'):
        migration['upgrade']()
    with pytest.raises(RuntimeError, match='SEPARATE_APPROVAL'):
        migration['downgrade']()


def test_delivered_review_and_sha256_match_generated_bytes():
    artifact = ROOT / 'backend/auth_mvp_migrations/companies_update.review.sql'
    payload = artifact.read_bytes()
    assert payload == plan.review_sql().encode('utf-8')
    assert artifact.with_suffix('.sql.sha256').read_text().split()[0] == sha256(payload).hexdigest()


def test_admin_grant_is_separate_strictly_scoped_and_revokes_sessions_atomically():
    sql = plan.grant_review_sql()
    assert sql.endswith('ROLLBACK;\n') and 'COMMIT;' not in sql
    assert sql.count('INSERT INTO public.membership_permissions') == 1
    assert "WHERE email='admin@entreprise2.com'" in sql
    assert "company_id=2 AND state='active' AND role='company_admin'" in sql
    assert "VALUES (member,'companies:update','company_admin')" in sql
    assert 'INTO STRICT' in sql and 'ON CONFLICT' not in sql
    assert 'AUTH_PERM_ALREADY_GRANTED_REVIEW_REQUIRED' in sql
    assert sql.index('FROM public.local_users') < sql.index('FROM public.external_identities')
    assert sql.index('FROM public.external_identities') < sql.index('FROM public.company_memberships')
    assert 'SET revoked_at=revoke_time' in sql
    assert 'WHERE user_id=locked_user AND revoked_at IS NULL' in sql
    assert not any(line.lstrip().startswith('GRANT ') for line in sql.splitlines())
    assert 'UPDATE public.local_credentials' not in sql
    assert 'UPDATE public.company_memberships' not in sql
    artifact = ROOT / 'backend/auth_mvp_migrations/company_admin_grant.review.sql'
    assert artifact.read_bytes() == sql.encode('utf-8')
    assert artifact.with_suffix('.sql.sha256').read_text().split()[0] == sha256(artifact.read_bytes()).hexdigest()
