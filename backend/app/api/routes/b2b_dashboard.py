"""Explicit professional surface. Never mounts legacy CRUD or a default engine."""
from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from app.api.b2b import security_error, session_reference_from_request
from app.api.routes.b2b_login import HEADERS
from app.b2b_runtime import B2BRouteRuntime
from app.core.b2b_browser import BrowserAuthProfile
from app.core.b2b_dashboard import DASHBOARD_PATH
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable


def create_b2b_dashboard_router(*, runtime, profile, qualification_guard):
    if (type(runtime) is not B2BRouteRuntime or type(profile) is not BrowserAuthProfile
            or not callable(qualification_guard)):
        raise ValueError('EXPLICIT_DASHBOARD_QUALIFICATION_REQUIRED')
    router = APIRouter()

    @router.get(DASHBOARD_PATH)
    def dashboard(request: Request, company_id: int = Query(gt=0),
                  start_time: datetime = Query(), end_time: datetime = Query()):
        try:
            if request.url.scheme + '://' + request.url.netloc != profile.origin:
                raise CallerProviderUnavailable()
            reference = session_reference_from_request(request)
            keys = ('company_id', 'start_time', 'end_time')
            if (set(request.query_params) != set(keys)
                    or any(len(request.query_params.getlist(key)) != 1 for key in keys)
                    or request.headers.getlist('origin') not in ([], [profile.origin])
                    or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])):
                raise CallerForbidden()
            if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                    or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                    or getattr(request.app.state, 'b2b_runtime', None) is not None):
                raise CallerProviderUnavailable()
            profile.check(runtime.sql)
            if qualification_guard(runtime.sql) is not None:
                raise CallerProviderUnavailable()
            with runtime.authorized_company_dashboard(reference=reference, company_id=company_id) as db:
                # Import only at the authorized business boundary, never app.main.
                from app.services.dashboard_service import DashboardService
                try:
                    result = DashboardService(db).get_dashboard(company_id=company_id,
                        start_time=start_time, end_time=end_time)
                except ValueError:
                    raise HTTPException(400, 'INVALID_DASHBOARD_FILTERS') from None
                return JSONResponse(result.model_dump(mode='json'), headers=HEADERS)
        except Exception as error:
            mapped = error if isinstance(error, HTTPException) else security_error(error)
            return JSONResponse({'detail': mapped.detail}, status_code=mapped.status_code,
                                headers={**HEADERS, **(mapped.headers or {})})

    return router
