"""Offline migration/contract invariants, never execute PostgreSQL here."""
import hashlib
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import pytest
from app import invitation_activation
from app import permissions_management_activation as contract

ROOT=Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def no_real_database_or_network(monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('No live database or network allowed')
    monkeypatch.setattr('sqlalchemy.engine.Engine.connect',forbidden)
    monkeypatch.setattr('socket.create_connection',forbidden)


def test_review_is_exact_current_ddl_bounded_writer_and_rollback():
    path=contract.SQL_DIR/'rbac_04_2_02.review.sql'
    raw=path.read_bytes()
    assert raw.decode()==contract.review_sql()
    assert hashlib.sha256(raw).hexdigest()==path.with_suffix('.sql.sha256').read_text().split()[0]
    assert raw.decode().strip().endswith('ROLLBACK;')
    assert "current_database() IS DISTINCT FROM current_setting('rbac042.approved_database', true)" in raw.decode()
    sql=contract.writer_sql()
    assert 'SECURITY DEFINER SET search_path = pg_catalog, pg_temp' in sql
    assert 'GRANT EXECUTE ON FUNCTION '+contract.WRITER_SIGNATURE+' TO ui47_app' in sql
    assert 'GRANT SELECT(membership_id,version)' in sql
    assert not any('GRANT '+right+' ON public.membership_permissions' in sql for right in ('ALL','INSERT','DELETE','UPDATE'))
    assert 'REVOKE ALL ON FUNCTION '+contract.WRITER_SIGNATURE+' FROM PUBLIC' in sql
    assert 'SET revoked_at=sampled' in sql and 'INSERT INTO public.permission_change_audit' in sql
    assert 'COMMIT;' not in sql  # Outer Python transaction alone owns commit.


def test_only_prepared_authority_is_added_to_exact_role_check():
    from app.core.authorization import Role,Permission,_role_permissions
    assert Permission.PERMISSIONS_MANAGE in _role_permissions(Role.COMPANY_ADMIN)
    for role in (Role.READER,Role.TECHNICIAN):assert Permission.PERMISSIONS_MANAGE not in _role_permissions(role)
    read={'companies:read','assets:read','measurements:read','predictions:read'}
    assert {p.value for p in _role_permissions(Role.READER)}==read
    assert {p.value for p in _role_permissions(Role.TECHNICIAN)}==read|{'maintenance:write'}
    assert {p.value for p in _role_permissions(Role.COMPANY_ADMIN)}==read|{
        'maintenance:write','memberships:manage','companies:update','predictions:analyze','permissions:manage'}
    assert 'INSERT INTO public.membership_permissions' not in contract.storage_sql()
    assert 'permissions:manage' in contract.storage_sql()
    assert 'ENABLE ALWAYS TRIGGER rbac042_grant_version' in contract.storage_sql()


def test_migration_refuses_without_explicit_approval_and_identity_guard(monkeypatch):
    path=contract.SQL_DIR/'versions/rbac_042_permissions.py'
    spec=importlib.util.spec_from_file_location('rbac042_guarded_migration',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert module.down_revision==invitation_activation.REVISION
    for attributes in ({},{'auth_mvp_explicit':True},{'auth_mvp_explicit':True,'rbac042_schema_explicit':True}):
        op=SimpleNamespace(get_context=lambda:SimpleNamespace(config=SimpleNamespace(attributes=attributes)))
        monkeypatch.setattr(module,'op',op)
        with pytest.raises(RuntimeError,match='APPROVAL'):module.upgrade()
    with pytest.raises(RuntimeError,match='REVIEW'):module.downgrade()


def test_real_alembic_offline_render_has_exact_storage_writer_and_revision_without_connection():
    from alembic.config import Config
    from alembic import command
    import io
    output=io.StringIO();cfg=Config();backend=ROOT/'backend'
    cfg.set_main_option('script_location',str(backend/'auth_mvp_migrations'))
    cfg.set_main_option('path_separator','newline')
    cfg.set_main_option('version_locations','\n'.join(str(backend/p) for p in (
        'migrations/versions','general_migrations/versions','auth_mvp_migrations/versions')))
    cfg.attributes.update(auth_mvp_explicit=True,rbac042_schema_explicit=True,rbac042_schema_identity_guard=lambda c:None)
    cfg.output_buffer=output
    command.upgrade(cfg,contract.SOURCE_REVISION+':'+contract.REVISION,sql=True)
    sql=output.getvalue()
    assert sql.count('CREATE TABLE public.membership_permission_versions')==1
    assert sql.count('CREATE TABLE public.permission_change_audit')==1
    assert sql.count('CREATE FUNCTION public.rbac042_change_permissions_v1(')==1
    assert "SET version_num='rbac_042_permissions'" in sql
    assert 'GRANT DELETE' not in sql and 'GRANT ALL' not in sql


def test_old_invitation_guard_keeps_exact_old_revision_before_shared_invariants(monkeypatch):
    called=[]
    monkeypatch.setattr(invitation_activation,'check_storage_invariants',lambda c:called.append(c))
    wrong=SimpleNamespace(execute=lambda *args:SimpleNamespace(scalar_one=lambda:contract.REVISION))
    with pytest.raises(ValueError):invitation_activation.after(wrong)
    assert called==[]
    right=SimpleNamespace(execute=lambda *args:SimpleNamespace(scalar_one=lambda:invitation_activation.REVISION))
    invitation_activation.after(right)
    assert called==[right]


def test_new_qualification_fails_on_wrong_revision_before_any_legacy_invariant(monkeypatch):
    called=[]
    monkeypatch.setattr(invitation_activation,'check_storage_invariants',lambda c:called.append(c))
    connection=SimpleNamespace(dialect=SimpleNamespace(name='postgresql'),execute=lambda *args:SimpleNamespace(scalar_one=lambda:contract.SOURCE_REVISION))
    with pytest.raises(ValueError):contract.qualify(connection)
    assert called==[]
