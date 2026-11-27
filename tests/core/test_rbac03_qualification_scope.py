"""Offline confinement checks only. Real qualification requires operator approval."""
import importlib.util
from pathlib import Path
import pytest
from sqlalchemy import MetaData, Table, Column, Integer, select
from sqlalchemy.dialects.postgresql import dialect


@pytest.fixture
def q():
    path=Path(__file__).resolve().parents[1]/'rbac03_pg_qualification.py'
    spec=importlib.util.spec_from_file_location('rbac03_qualification_scope',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_test_metadata_has_only_qualification_foreign_keys_and_same_source_constraints(q):
    md=q.metadata()
    assert len(md.tables)==10
    for original in q.SOURCES:
        clone=md.tables[q.SCHEMA+'.'+original.name]
        assert tuple(clone.c.keys())==tuple(original.c.keys())
        assert {c.name for c in clone.constraints}=={c.name for c in original.constraints}
        assert all(fk.column.table.schema==q.SCHEMA for fk in clone.foreign_keys)


@pytest.mark.parametrize('statement',[
    'SELECT state FROM public.local_users WHERE id=%(id)s FOR UPDATE',
    'DELETE FROM public.local_login_buckets WHERE window_started<clock_timestamp()',
    'SET LOCAL search_path = public',
    'SET LOCAL search_path TO public,pg_catalog',
    'SELECT id FROM "public".company_memberships',
])
def test_raw_sql_is_routed_without_changing_bound_values(q,statement):
    routed=q.route_sql(statement)
    assert 'public' not in routed and q.SCHEMA in routed
    assert ('%(id)s' in statement)==('%(id)s' in routed)


def test_unknown_namespace_and_legacy_lock_routine_fail_closed(q):
    with pytest.raises(ValueError):q.route_sql("SELECT 'public'")
    with pytest.raises(ValueError):q.route_sql('SELECT * FROM b2b_lock.lock_user_v1(1)')


def test_review_never_targets_production_and_requires_explicit_role_scope(q):
    sql=q.review_sql()
    assert sql==q.review_sql()
    assert 'public.' not in sql and sql.endswith('ROLLBACK;\n')
    assert sql.count('CREATE TABLE ')==10
    assert 'NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT' in sql
    assert 'DROP SCHEMA' not in sql  # Cleanup separately explicit in bound plan.
    assert q.plan()['schema']==q.SCHEMA
