"""Read only access overview using the existing professional bearer and locks."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.b2b_runtime import B2BRouteRuntime
from app.core.b2b_browser import BrowserAuthProfile
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable

ACCESS_PATH = '/api/v1/auth/access'


def create_professional_access_router(*, runtime, profile):
    if type(runtime) is not B2BRouteRuntime or type(profile) is not BrowserAuthProfile:
        raise ValueError('PROFESSIONAL_ACCESS_RUNTIME_REQUIRED')
    router = APIRouter()

    @router.get(ACCESS_PATH)
    def access(request: Request):
        try:
            reference = session_reference_from_request(request)
            if (request.url.scheme + '://' + request.url.netloc != profile.origin
                    or request.headers.getlist('origin') not in ([], [profile.origin])
                    or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                    or request.query_params or len(request.headers.getlist('x-company-id')) != 1):
                raise CallerForbidden()
            if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                    or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                    or getattr(request.app.state, 'b2b_runtime', None) is not None):
                raise CallerProviderUnavailable()
            company = positive(request.headers['x-company-id'])
            profile.check(runtime.sql)
            result = runtime.access_overview(reference=reference, company_id=company)
            return JSONResponse(result, headers=HEADERS)
        except Exception as error:
            public = error if isinstance(error, HTTPException) else security_error(error)
            return JSONResponse({'detail': public.detail}, status_code=public.status_code,
                                headers={**HEADERS, **(public.headers or {})})

    return router
