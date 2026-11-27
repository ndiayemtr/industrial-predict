"""Compile PostgreSQL DDL only; never open a database or execute a migration."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.schema import CreateIndex, CreateTable

from app.models.company import Company
from app.models.professional_account import LocalUserRecord, MembershipRecord
from app.models.company_invitation import CompanyInvitationRecord


def revision():
    path = Path(__file__).parents[2] / 'backend/auth_mvp_migrations/versions/inv_0001_company_invitations.py'
    spec = importlib.util.spec_from_file_location('invitation_revision_test', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_postgresql_schema_is_minimal_without_cleartext_token_or_role_grants():
    table = CompanyInvitationRecord.__table__
    ddl = str(CreateTable(table).compile(dialect=dialect()))
    indexes = '\n'.join(str(CreateIndex(i).compile(dialect=dialect())) for i in table.indexes)
    assert table.name == 'company_invitations'
    assert len(table.foreign_key_constraints) == 4
    assert 'secret_digest' in table.c and 'token' not in table.c
    assert table.c.requested_role.nullable and table.c.secret_digest.unique
    assert 'ck_invitations_acceptance' in ddl and 'TIMESTAMP WITH TIME ZONE' in ddl
    assert "WHERE state = 'pending'" in indexes and 'UNIQUE INDEX' in indexes
    assert not any(word in ddl.upper() for word in ['GRANT ', 'APPLICATION_SESSIONS', 'PASSWORD_HASH'])


@pytest.mark.parametrize('attributes', [{}, {'rbac03_schema_explicit': True},
    {'rbac03_schema_explicit': True, 'auth_mvp_explicit': True}])
def test_revision_cannot_touch_any_database_without_separate_guard(attributes):
    module = revision()
    module.op = SimpleNamespace(get_context=lambda: SimpleNamespace(config=SimpleNamespace(attributes=attributes)))
    assert module.down_revision == 'perm_0001_companies_update'
    with pytest.raises(RuntimeError, match='SEPARATE_APPROVAL_REQUIRED'): module.upgrade()
    with pytest.raises(RuntimeError, match='SEPARATE_REVIEW'): module.downgrade()
