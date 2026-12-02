"""Opt-in GET/PATCH only. No registration, default grants or runtime creation."""
import re
from fastapi import APIRouter, HTTPException, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.core.b2b_browser import BrowserAuthProfile
from app.schemas.company_permissions import PermissionPatchRequest, PermissionPrecondition
from app.services.company_permissions import CompanyPermissionService, PermissionAdministrationError

PERMISSIONS_PATH = re.compile(r'/api/v1/professional/users/[1-9][0-9]*/permissions\Z')


class PrivateValidationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        async def private(request):
            try:
                return await handler(request)
            except RequestValidationError:
                # FastAPI's ordinary errors include rejected input, possibly
                # attacker-supplied credentials or private administration text.
                return JSONResponse({'detail': 'INVALID_PERMISSION_REQUEST'}, status_code=422, headers=HEADERS)
        return private


def create_company_user_permissions_router(*, runtime, profile, service):
    if type(profile) is not BrowserAuthProfile or type(service) is not CompanyPermissionService or service.runtime is not runtime:
        raise ValueError('PERMISSION_SERVICE_RUNTIME_REQUIRED')
    router = APIRouter(route_class=PrivateValidationRoute)

    def admission(request):
        reference = session_reference_from_request(request)
        if (request.url.scheme+'://'+request.url.netloc != profile.origin
                or request.headers.getlist('origin') not in ([], [profile.origin])
                or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                or len(request.headers.getlist('x-company-id')) != 1 or request.query_params):
            raise CallerForbidden()
        if request.method == 'PATCH' and request.headers.getlist('origin') != [profile.origin]:
            raise CallerForbidden()
        if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                or getattr(request.app.state, 'b2b_runtime', None) is not None):
            raise CallerProviderUnavailable()
        profile.check(runtime.sql)
        return reference, positive(request.headers['x-company-id'])

    def failure(error):
        if isinstance(error, PermissionAdministrationError):
            return JSONResponse({'detail': error.code}, status_code=error.status, headers=HEADERS)
        public = error if isinstance(error, HTTPException) else security_error(error)
        return JSONResponse({'detail': public.detail}, status_code=public.status_code, headers=HEADERS)

    def respond(value):
        return JSONResponse(value.model_dump(mode='json'), headers={**HEADERS, 'ETag': value.access.etag
            if hasattr(value, 'access') else value.etag})

    @router.get('/api/v1/professional/users/{user_id}/permissions')
    def read(request: Request, user_id: int = Path(gt=0, le=2147483647)):
        try:
            reference, company = admission(request)
            return respond(service.read(reference=reference, company_id=company, user_id=user_id))
        except Exception as error:
            return failure(error)

    @router.patch('/api/v1/professional/users/{user_id}/permissions')
    def patch(data: PermissionPatchRequest, request: Request, user_id: int = Path(gt=0, le=2147483647)):
        try:
            reference, company = admission(request)
            values = request.headers.getlist('if-match')
            if not values:
                raise PermissionAdministrationError(428, 'PERMISSION_PRECONDITION_REQUIRED')
            try:
                if len(values) != 1:
                    raise ValueError()
                precondition = PermissionPrecondition(if_match=values[0])
            except ValueError:
                raise PermissionAdministrationError(422, 'INVALID_PERMISSION_PRECONDITION') from None
            return respond(service.patch(reference=reference, company_id=company, user_id=user_id,
                request=data, if_match=precondition.if_match))
        except Exception as error:
            return failure(error)
    return router
