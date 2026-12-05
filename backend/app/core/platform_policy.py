"""Platform administration is NOT a company role or a business permission."""
from datetime import timedelta
from app.core.professional_permission_delegation import DELEGABLE_PERMISSIONS
CAPABILITIES = frozenset(('directory:read','admins:read','permissions:read','permissions:write'))
POLICY_VERSION = 'platform-administration-v1'
AUTH_FRESHNESS = timedelta(minutes=10)
COMPANY_ACCESS = 'platform:company:read'

def delegation_error(*, actor_id, target_id, target_role, target_active, company_id, permission, entitlements, remove=False):
    if actor_id == target_id: return 'SELF_MODIFICATION'
    if target_role != 'company_admin' or not target_active: return 'TARGET_INELIGIBLE'
    if permission not in DELEGABLE_PERMISSIONS: return 'PERMISSION_NOT_DELEGABLE'
    if (company_id,COMPANY_ACCESS) not in entitlements: return 'COMPANY_FORBIDDEN'
    flags=entitlements.get((company_id,permission))
    if flags is None or not flags[1 if remove else 0]: return 'DELEGATION_FORBIDDEN'
    return None
