"""Read-only projections of AUTH-MVP capabilities, never resource authorization.

The authenticated actor is authorized by B2BRouteRuntime before this reader.
The subject is a database projection, NOT a fabricated authenticated identity.
"""
from app.services.user_identity import member_labels
from dataclasses import dataclass, replace

from sqlalchemy import select

from app.core.authorization import Permission, Role, _role_permissions
from app.core.caller_session import CallerProviderUnavailable
from app.models.professional_account import LocalUserRecord, MembershipRecord, MembershipPermissionRecord

CATALOG_VERSION = 'auth-mvp-capabilities-v1'


@dataclass(frozen=True)
class Capability:
    module: str
    action: str
    label: str
    permissions: tuple[Permission, ...] = ()
    availability: str = 'ACTIVE'
    precondition: str | None = None
    authority_defined: bool = True


P = Permission
READS = (P.COMPANIES_READ, P.ASSETS_READ, P.MEASUREMENTS_READ)
CATALOG = (
    Capability('dashboard', 'read', 'Consulter le Dashboard', READS),
    Capability('companies', 'read', 'Consulter les entreprises', (P.COMPANIES_READ,)),
    Capability('companies', 'update', 'Modifier les informations de l’entreprise', (P.COMPANIES_UPDATE,)),
    Capability('companies', 'create', 'Créer une entreprise', (P.COMPANIES_CREATE,), 'INACTIVE'),
    Capability('companies', 'delete', 'Supprimer une entreprise', availability='INACTIVE', authority_defined=False),
    *tuple(Capability(module, 'read', label, (P.ASSETS_READ,)) for module, label in (
        ('sites', 'Consulter les sites'), ('equipments', 'Consulter les équipements'), ('sensors', 'Consulter les capteurs'))),
    *tuple(Capability(module, action, label, availability='INACTIVE', authority_defined=False)
        for module in ('sites', 'equipments', 'sensors')
        for action, label in (('create', 'Créer'), ('update', 'Modifier'), ('delete', 'Supprimer'))),
    Capability('assets', 'deactivate', 'Désactiver une ressource industrielle', availability='FUTURE', authority_defined=False),
    Capability('assets', 'move', 'Déplacer une ressource industrielle', availability='FUTURE', authority_defined=False),
    Capability('measurements', 'read', 'Consulter les mesures', (P.MEASUREMENTS_READ,)),
    *tuple(Capability('measurements', action, label, availability='INACTIVE', authority_defined=False)
        for action, label in (('create', 'Créer une mesure'), ('update', 'Corriger une mesure'), ('delete', 'Supprimer une mesure'))),
    Capability('predictions', 'read', 'Consulter les prédictions', (P.PREDICTIONS_READ,)),
    Capability('predictions', 'analyze_p101', 'Analyser une anomalie thermique P101', (P.PREDICTIONS_ANALYZE,),
        precondition='P101_DATA_AND_PROVENANCE_REQUIRED'),
    Capability('predictions', 'health_score', 'Calculer un indice de santé', availability='INACTIVE', authority_defined=False),
    Capability('predictions', 'rul', 'Calculer une durée de vie utile restante', availability='INACTIVE', authority_defined=False),
    Capability('recommendations', 'read', 'Consulter les recommandations', (P.PREDICTIONS_READ,), 'INACTIVE'),
    Capability('recommendations', 'generate', 'Générer des recommandations', (P.PREDICTIONS_READ, P.MAINTENANCE_WRITE), 'INACTIVE'),
    Capability('recommendations', 'approve', 'Approuver une recommandation', availability='FUTURE', authority_defined=False),
    Capability('maintenance', 'read', 'Consulter les interventions', (P.ASSETS_READ,)),
    Capability('maintenance', 'create', 'Créer une intervention', (P.MAINTENANCE_WRITE,), 'INACTIVE'),
    Capability('maintenance', 'update', 'Modifier une intervention', (P.MAINTENANCE_WRITE,), 'INACTIVE'),
    Capability('maintenance', 'delete', 'Supprimer une intervention', availability='INACTIVE', authority_defined=False),
    *tuple(Capability('maintenance', action, label, availability='FUTURE', authority_defined=False)
        for action, label in (('plan', 'Planifier'), ('assign', 'Affecter'), ('close', 'Clôturer'), ('approve', 'Approuver'))),
    Capability('users', 'read', 'Consulter les collaborateurs', (P.MEMBERSHIPS_MANAGE,)),
    Capability('invitations', 'read', 'Consulter les invitations', (P.MEMBERSHIPS_MANAGE,)),
    Capability('invitations', 'create', 'Inviter un collaborateur', (P.MEMBERSHIPS_MANAGE,), precondition='INVITATION_POLICY_REQUIRED'),
    Capability('invitations', 'revoke', 'Révoquer une invitation', (P.MEMBERSHIPS_MANAGE,), precondition='INVITATION_POLICY_REQUIRED'),
    Capability('invitations', 'accept', 'Accepter une invitation', precondition='RECIPIENT_IDENTITY_REQUIRED'),
    Capability('permissions', 'read_self', 'Consulter Mes accès'),
    Capability('permissions', 'read_collaborator', 'Consulter les accès des collaborateurs', (P.MEMBERSHIPS_MANAGE,)),
    Capability('permissions', 'manage', 'Modifier les permissions', availability='FUTURE', authority_defined=False),
    Capability('notifications', 'read', 'Consulter les notifications', availability='FUTURE', authority_defined=False),
    Capability('reports', 'read', 'Consulter les rapports', availability='FUTURE', authority_defined=False),
    Capability('reports', 'export', 'Exporter des données', availability='FUTURE', authority_defined=False),
    Capability('settings', 'manage', 'Gérer les paramètres', availability='FUTURE', authority_defined=False),
)


def read_collaborator_access(db, *, company_id, user_id, invitations_installed=False, permissions_management_installed=False):
    # One statement provides a coherent subject/grants projection, including zero grants.
    statement = select(MembershipRecord.id.label('membershipId'), MembershipRecord.user_id.label('userId'),
        MembershipRecord.role, MembershipRecord.state.label('membershipState'),
        LocalUserRecord.state.label('accountState'), MembershipPermissionRecord.permission,
        MembershipPermissionRecord.role.label('grantRole')).join(LocalUserRecord,
            LocalUserRecord.id == MembershipRecord.user_id).outerjoin(MembershipPermissionRecord,
            MembershipPermissionRecord.membership_id == MembershipRecord.id).where(
            MembershipRecord.company_id == company_id, MembershipRecord.user_id == user_id
        ).order_by(MembershipPermissionRecord.permission)
    rows = db.execute(statement).mappings().all()
    if not rows:
        return None  # Same result for absent user and foreign company.
    subject = rows[0]
    if any(any(row[key] != subject[key] for key in ('membershipId', 'userId', 'role', 'membershipState', 'accountState')) for row in rows):
        raise CallerProviderUnavailable()
    if subject['accountState'] not in ('active', 'suspended') or subject['membershipState'] not in ('active', 'inactive'):
        raise CallerProviderUnavailable()
    assigned = [r['permission'] for r in rows if r['permission'] is not None]
    issues = []
    try:
        ceiling = _role_permissions(Role(subject['role']))
    except ValueError:
        ceiling = frozenset()
        issues.append('UNKNOWN_ROLE')
    for row in rows:
        if row['permission'] is None:
            continue
        try:
            permission = P(row['permission'])
            if permission not in ceiling:
                issues.append('ROLE_PERMISSION_MISMATCH')
        except ValueError:
            issues.append('UNKNOWN_PERMISSION')
        if row['grantRole'] != subject['role']:
            issues.append('GRANT_ROLE_MISMATCH')
    active = subject['accountState'] == 'active' and subject['membershipState'] == 'active'
    coherent = not issues and len(set(assigned)) == len(assigned)
    if not coherent:
        issues.append('INCOHERENT_PERMISSION_SNAPSHOT')
    effective = {P(value) for value in assigned} if active and coherent else set()
    capabilities = []
    for item in CATALOG:
        if permissions_management_installed and item.module == 'permissions' and item.action == 'manage':
            item = replace(item, permissions=(P.MEMBERSHIPS_MANAGE, P.PERMISSIONS_MANAGE), availability='ACTIVE',
                authority_defined=True, precondition='PERMISSION_TARGET_AND_DELEGATION_REQUIRED')
        availability = 'INACTIVE' if item.module == 'invitations' and not invitations_installed else item.availability
        eligible = all(permission in ceiling for permission in item.permissions) if item.authority_defined else None
        permission_status = ('ALLOW' if active and coherent and eligible and all(p in effective for p in item.permissions)
                             else 'DENY') if item.authority_defined else 'NOT_DEFINED'
        if item.authority_defined and permission_status == 'DENY':
            status = 'FORBIDDEN'
            reason = ('INCOHERENT_PERMISSION_SNAPSHOT' if not coherent else 'ACCOUNT_INACTIVE' if subject['accountState'] != 'active'
                      else 'MEMBERSHIP_INACTIVE' if not active else 'ROLE_INCOMPATIBLE' if not eligible else 'MISSING_PERMISSION')
        elif availability != 'ACTIVE':
            status, reason = 'UNAVAILABLE', 'FEATURE_FUTURE' if availability == 'FUTURE' else 'FEATURE_NOT_ACTIVE'
        elif item.precondition:
            status, reason = 'PRECONDITION_REQUIRED', item.precondition
        else:
            status, reason = 'AUTHORIZED', 'GENERAL_ACCESS_ALLOWED'
        capabilities.append(dict(module=item.module, action=item.action, label=item.label,
            requiredPermissions=[p.value for p in item.permissions], roleCompatible=eligible,
            permissionStatus=permission_status, availability=availability, status=status, reason=reason))
    label = member_labels(db,company_id,{user_id},active_only=False).get(user_id)
    return dict(**({'displayName':label} if label else {}),catalogVersion=CATALOG_VERSION, userId=user_id, companyId=company_id,
        membershipId=subject['membershipId'], role=subject['role'], accountState=subject['accountState'],
        membershipState=subject['membershipState'], assignedPermissions=assigned,
        effectivePermissions=sorted(p.value for p in effective), incompatibilities=sorted(set(issues)),
        scope=dict(companyId=company_id, level='COMPANY', siteIds=None, equipmentIds=None),
        resourceAuthorization='NOT_EVALUATED', capabilities=capabilities)
