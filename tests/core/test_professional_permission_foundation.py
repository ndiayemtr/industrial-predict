"""Isolated RBAC-04.2 policy/DTO/SQL review tests; no DEV or runtime writer."""
from dataclasses import replace, FrozenInstanceError
import json
from pathlib import Path
import re
import socket
import sqlite3
import sys
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy.engine import Engine

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))
from app.core.authorization import AccountState as A, MembershipState as M, Permission, Role, _role_permissions
from app.core.professional_permission_delegation import (
    MANAGEMENT_AUTHORITY, DELEGABLE_PERMISSIONS, PROTECTED_PERMISSIONS,
    DelegationReason as R, PermissionSubject, administration_decision, permission_decision,
    delta_decision, prepared_role_ceiling,
)
from app.schemas.company_permissions import (
    PermissionManagementRead, PermissionPatchRequest, PermissionPatchResponse, PermissionPrecondition,
    permission_etag, parse_permission_etag, require_permission_version,
)


@pytest.fixture(autouse=True)
def no_runtime_io(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('Network/application database access forbidden in foundation tests')
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(Engine, 'connect', forbidden)


def subjects():
    return (
        PermissionSubject(1, 7, 11, Role.COMPANY_ADMIN, A.ACTIVE, M.ACTIVE,
                          prepared_role_ceiling(Role.COMPANY_ADMIN)),
        PermissionSubject(2, 7, 12, Role.COMPANY_ADMIN, A.ACTIVE, M.ACTIVE,
                          frozenset(('companies:read',))),
    )


def test_explicit_authority_and_owned_right_allow_a_delta_without_mutation():
    actor, target = subjects()
    before = (actor.assigned_permissions, target.assigned_permissions)
    assert delta_decision(actor, target, add=('predictions:read',), remove=('companies:read',)).allowed
    assert before == (actor.assigned_permissions, target.assigned_permissions)
    with pytest.raises(FrozenInstanceError):
        actor.user_id = 3


@pytest.mark.parametrize('missing', ['memberships:manage', MANAGEMENT_AUTHORITY])
def test_actor_needs_both_explicit_authorities(missing):
    actor, target = subjects()
    actor = replace(actor, assigned_permissions=actor.assigned_permissions - {missing})
    assert administration_decision(actor, target).reason is R.ACTOR_NOT_AUTHORIZED


@pytest.mark.parametrize('field,value,reason', [
    ('company_id', 9, R.FOREIGN_COMPANY), ('user_id', 1, R.SELF_MODIFICATION),
    ('membership_id', 11, R.INVALID_SNAPSHOT), ('account_state', A.SUSPENDED, R.TARGET_INACTIVE),
    ('membership_state', M.INACTIVE, R.TARGET_INACTIVE), ('user_id', True, R.INVALID_SNAPSHOT),
    ('role', 'company_admin', R.INVALID_SNAPSHOT),
])
def test_target_admission(field, value, reason):
    actor, target = subjects()
    assert administration_decision(actor, replace(target, **{field: value})).reason is reason


@pytest.mark.parametrize('state', [A.SUSPENDED, 'active', None])
def test_inactive_or_untyped_actor_denied(state):
    actor, target = subjects()
    assert not administration_decision(replace(actor, account_state=state), target).allowed


@pytest.mark.parametrize('permission,reason', [
    ('future:write', R.UNKNOWN_PERMISSION), ('memberships:manage', R.PROTECTED_PERMISSION),
    (MANAGEMENT_AUTHORITY, R.PROTECTED_PERMISSION), ('companies:create', R.NOT_DELEGABLE),
    (True, R.UNKNOWN_PERMISSION),
])
def test_protected_unknown_and_platform_rights(permission, reason):
    assert permission_decision(*subjects(), permission).reason is reason


def test_actor_cannot_grant_or_remove_a_right_they_do_not_hold():
    actor, target = subjects()
    actor = replace(actor, assigned_permissions=actor.assigned_permissions - {'predictions:read'})
    for add, remove in [(('predictions:read',), ()), ((), ('predictions:read',))]:
        assert delta_decision(actor, target, add=add, remove=remove).reason is R.ACTOR_PERMISSION_MISSING


@pytest.mark.parametrize('role', [Role.READER, Role.TECHNICIAN])
def test_p101_analysis_stays_above_reader_and_technician_ceiling(role):
    actor, target = subjects()
    assert permission_decision(actor, replace(target, role=role), 'predictions:analyze').reason is R.ROLE_INCOMPATIBLE


@pytest.mark.parametrize('role', list(Role))
def test_prepared_authority_changes_only_the_company_admin_ceiling(role):
    expected = frozenset(p.value for p in _role_permissions(role))
    assert prepared_role_ceiling(role) == expected | ({MANAGEMENT_AUTHORITY} if role is Role.COMPANY_ADMIN else set())
    assert 'companies:create' not in prepared_role_ceiling(role)
    assert Permission.PERMISSIONS_MANAGE.value == MANAGEMENT_AUTHORITY  # Explicit opt-in authority; never a grant.


@pytest.mark.parametrize('bad', [None, {}, True])
def test_client_objects_are_not_trusted_subjects(bad):
    actor, target = subjects()
    assert not administration_decision(bad, target).allowed
    assert not administration_decision(actor, bad).allowed


def test_incompletely_constructed_subject_fails_closed():
    actor, target = subjects()
    assert administration_decision(object.__new__(PermissionSubject), target).reason is R.INVALID_SNAPSHOT


@pytest.mark.parametrize('add,remove', [
    ((), ()), (('companies:read', 'companies:read'), ()),
    ((), ('companies:read', 'companies:read')), (('companies:read',), ('companies:read',)),
    (['companies:read'], ()), ((True,), ()),
])
def test_pure_delta_validation(add, remove):
    assert delta_decision(*subjects(), add=add, remove=remove).reason is R.INVALID_DELTA


def test_incoherent_existing_grants_fail_closed():
    actor, target = subjects()
    assert not administration_decision(actor, replace(target, assigned_permissions=frozenset(('future:write',)))).allowed
    assert not administration_decision(replace(actor, role=Role.READER), target).allowed


def read_payload():
    return dict(companyId=7, userId=2, membershipId=12, role='company_admin', accountState='active',
        membershipState='active', assignedPermissions=['companies:read'], effectivePermissions=['companies:read'],
        delegablePermissions=['companies:read', 'predictions:read'],
        lockedPermissions=[dict(permission=MANAGEMENT_AUTHORITY, reason='PROTECTED_PERMISSION')],
        scope=dict(companyId=7, level='COMPANY', siteIds=None, equipmentIds=None),
        version=4, etag=permission_etag(12, 4))


def test_strict_get_roundtrip_and_company_only_scope():
    dto = PermissionManagementRead.model_validate_json(json.dumps(read_payload()))
    assert dto.scope.level == 'COMPANY' and dto.resourceAuthorization == 'NOT_EVALUATED'
    assert PermissionManagementRead.model_validate_json(dto.model_dump_json()) == dto


@pytest.mark.parametrize('changes', [
    {'companyId': True}, {'version': '4'}, {'version': -1}, {'etag': '"permissions-v1-13-4"'},
    {'assignedPermissions': ['companies:create']}, {'effectivePermissions': ['predictions:read']},
    {'assignedPermissions': ['companies:read', 'companies:read']}, {'accountState': 'suspended'},
    {'delegablePermissions': [MANAGEMENT_AUTHORITY]}, {'session_token': 'must-not-be-accepted'},
    {'lockedPermissions': [dict(permission='companies:read', reason='ACTOR_PERMISSION_MISSING')]},
    {'scope': dict(companyId=8, level='COMPANY')}, {'scope': dict(companyId=7, level='SITE', siteIds=[1])},
])
def test_get_rejects_incoherent_or_sensitive_fields(changes):
    with pytest.raises(ValidationError):
        PermissionManagementRead.model_validate(read_payload() | changes)


def patch_payload():
    return dict(add=['predictions:read'], remove=[], reason='Accès demandé pour consultation')


@pytest.mark.parametrize('changes', [
    {'add': [], 'remove': []}, {'add': ['predictions:read', 'predictions:read']},
    {'remove': ['predictions:read']}, {'remove': ['companies:read', 'companies:read']},
    {'add': ['future:write']}, {'add': 'predictions:read'}, {'add': [True]},
    {'actorUserId': 1}, {'companyId': 7}, {'role': 'company_admin'}, {'version': 4},
    {'reason': '        '}, {'reason': ' leading reason'}, {'reason': 'reason\nwith control'},
    {'reason': 'x' * 501}, {'reason': 123},
])
def test_patch_is_strict(changes):
    with pytest.raises(ValidationError):
        PermissionPatchRequest.model_validate(patch_payload() | changes)


def test_valid_patch_and_protected_right_is_policy_denied_not_silently_removed():
    dto = PermissionPatchRequest.model_validate(patch_payload())
    assert delta_decision(*subjects(), add=tuple(dto.add), remove=tuple(dto.remove)).allowed
    dto = PermissionPatchRequest.model_validate(patch_payload() | {'add': [MANAGEMENT_AUTHORITY]})
    assert delta_decision(*subjects(), add=tuple(dto.add), remove=()).reason is R.PROTECTED_PERMISSION


@pytest.mark.parametrize('version', [0, 4, 9223372036854775807])
def test_strong_etag_and_version_check(version):
    value = permission_etag(12, version)
    assert parse_permission_etag(value) == (12, version)
    assert PermissionPrecondition(if_match=value).if_match == value
    require_permission_version(value, 12, version)
    with pytest.raises(ValueError, match='CONFLICT'):
        require_permission_version(value, 13, version)
    if version:
        with pytest.raises(ValueError, match='CONFLICT'):
            require_permission_version(value, 12, version - 1)


@pytest.mark.parametrize('value', [None, '*', 'W/"permissions-v1-12-4"', '"permissions-v1-12-4", "x"',
    'permissions-v1-12-4', ' "permissions-v1-12-4"', '"permissions-v1-012-4"',
    '"permissions-v1-12-04"', '"permissions-v1-2147483648-0"', '"permissions-v1-12-9223372036854775808"'])
def test_invalid_etags(value):
    with pytest.raises((ValueError, TypeError)):
        parse_permission_etag(value)
    with pytest.raises(ValidationError):
        PermissionPrecondition(if_match=value)


def test_commit_response_requires_audit_version_and_coherent_noop():
    value = dict(changed=True, previousVersion=3, access=read_payload(), auditEventId=str(uuid4()), revokedSessions=2)
    assert PermissionPatchResponse.model_validate_json(json.dumps(value)).changed
    for changes in ({'auditEventId': None}, {'previousVersion': 4}, {'revokedSessions': -1}, {'changed': False}):
        with pytest.raises(ValidationError):
            PermissionPatchResponse.model_validate_json(json.dumps(value | changes))
    value.update(changed=False, previousVersion=4, auditEventId=None, revokedSessions=0)
    assert not PermissionPatchResponse.model_validate_json(json.dumps(value)).changed


def test_review_sql_check_matches_prepared_matrix_without_postgresql():
    sql = (ROOT / 'backend/auth_mvp_migrations/rbac_04_2_permissions.review.sql').read_text(encoding='utf-8-sig')
    expression = re.search(r'ADD CONSTRAINT ck_membership_permissions_role_cap CHECK \((.*?)\n\);', sql, re.S).group(1)
    # Execute this SQL boolean expression in isolated SQLite only. PostgreSQL DDL,
    # trigger/lock/ACL behavior is explicitly NOT qualified by this test.
    with sqlite3.connect(':memory:') as db:
        for role in [r.value for r in Role] + ['platform_admin', 'unknown']:
            for permission in [p.value for p in Permission] + [MANAGEMENT_AUTHORITY, 'future:write']:
                actual = db.execute('SELECT (' + expression + ') FROM (SELECT ? AS role, ? AS permission)', (role, permission)).fetchone()[0]
                expected = role in {r.value for r in Role} and permission in prepared_role_ceiling(Role(role))
                assert bool(actual) is expected, (role, permission)


def test_sql_is_review_only_no_global_app_grant_or_session_side_effect():
    sql = (ROOT / 'backend/auth_mvp_migrations/rbac_04_2_permissions.review.sql').read_text(encoding='utf-8-sig')
    commands = '\n'.join(line for line in sql.splitlines() if not line.lstrip().startswith('--'))
    assert commands.strip().endswith('ROLLBACK;') and 'COMMIT;' not in commands
    assert not re.search(r'\bGRANT\b', commands, re.I)
    assert not re.search(r'\b(?:UPDATE|DELETE FROM|INSERT INTO) public.application_sessions', commands, re.I)
    assert 'SECURITY DEFINER' not in commands
    assert 'revoked_sessions integer NOT NULL' in commands


def test_active_runtime_does_not_mount_the_prepared_management_contract():
    import ast
    source = ast.parse((ROOT / 'backend/app/local_auth_runtime.py').read_text())
    installer = next(node for node in source.body if isinstance(node, ast.FunctionDef) and node.name == 'install_local_professional')
    defaults = dict(zip((a.arg for a in installer.args.kwonlyargs), installer.args.kw_defaults))
    assert ast.literal_eval(defaults['permissions_management']) is False
