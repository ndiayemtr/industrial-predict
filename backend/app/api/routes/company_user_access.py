"""Read-only collaborator capabilities; no business route or grant mutation."""
import re
from fastapi import APIRouter, HTTPException, Path, Request
from fastapi.responses import JSONResponse

from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.b2b_runtime import B2BRouteRuntime
from app.core.authorization import Permission
from app.core.b2b_browser import BrowserAuthProfile
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.services.professional_capabilities import read_collaborator_access

USER_ACCESS_PATH = re.compile(r'/api/v1/professional/users/[1-9][0-9]*/access\Z')


def create_company_user_access_router(*, runtime, profile, invitations_installed=False, permissions_management_installed=False):
    if type(runtime) is not B2BRouteRuntime or type(profile) is not BrowserAuthProfile or type(invitations_installed) is not bool:
        raise ValueError('PROFESSIONAL_USER_ACCESS_RUNTIME_REQUIRED')
    router = APIRouter()

    @router.get('/api/v1/professional/users/{user_id}/access')
    def access(request: Request, user_id: int = Path(gt=0, le=2147483647)):
        try:
            reference = session_reference_from_request(request)
            if (request.url.scheme + '://' + request.url.netloc != profile.origin
                    or request.headers.getlist('origin') not in ([], [profile.origin])
                    or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                    or len(request.headers.getlist('x-company-id')) != 1 or request.query_params):
                raise CallerForbidden()
            if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                    or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                    or getattr(request.app.state, 'b2b_runtime', None) is not None):
                raise CallerProviderUnavailable()
            company_id = positive(request.headers['x-company-id'])
            profile.check(runtime.sql)
            with runtime.authorized_company_read(reference=reference, company_id=company_id,
                    permissions=(Permission.MEMBERSHIPS_MANAGE,)) as db:
                result = read_collaborator_access(db, company_id=company_id, user_id=user_id,
                    invitations_installed=invitations_installed, permissions_management_installed=permissions_management_installed)
            if result is None:
                raise HTTPException(404, 'COLLABORATOR_UNAVAILABLE')
            return JSONResponse(result, headers=HEADERS)
        except Exception as error:
            public = error if isinstance(error, HTTPException) else security_error(error)
            return JSONResponse({'detail': public.detail}, status_code=public.status_code,
                headers={**HEADERS, **(public.headers or {})})

    return router
