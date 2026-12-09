from fastapi import APIRouter, HTTPException, Path, Query, Request
from app.api.b2b import security_error, session_reference_from_request
from app.api.routes.professional_business import positive
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.schemas.maintenance_effectiveness import EvaluateEffectiveness, EffectivenessRead, EffectivenessPage
from app.services.maintenance_effectiveness import MaintenanceEffectivenessService
from app.services.r102_history import RecordConflict


def create_maintenance_effectiveness_router(*, runtime, profile):
    router = APIRouter(prefix='/api/v1/maintenance', tags=['Maintenance effectiveness'])
    service = MaintenanceEffectivenessService(runtime)

    def call(request, mid, *, command=None, evaluation_id=None, page=1, history=False):
        try:
            if (request.url.scheme + '://' + request.url.netloc != profile.origin
                    or request.headers.getlist('origin') not in ([], [profile.origin])
                    or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                    or len(request.headers.getlist('x-company-id')) != 1):
                raise CallerForbidden()
            if command is not None and request.headers.getlist('origin') != [profile.origin]:
                raise CallerForbidden()
            if (set(request.query_params) - ({'page'} if history else set())
                    or any(len(request.query_params.getlist(k)) != 1 for k in request.query_params)):
                raise CallerForbidden()
            if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                    or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql):
                raise CallerProviderUnavailable()
            reference = session_reference_from_request(request)
            company = positive(request.headers['x-company-id'])
            profile.check(runtime.sql)
            return service.execute(reference=reference, company_id=company, maintenance_id=mid,
                                   command=command, evaluation_id=evaluation_id, page=page)
        except HTTPException:
            raise
        except RecordConflict as error:
            raise HTTPException(409, str(error)) from None
        except LookupError:
            raise HTTPException(404, 'MAINTENANCE_EVALUATION_NOT_FOUND') from None
        except Exception as error:
            raise security_error(error) from None

    @router.post('/{maintenance_id}/effectiveness', response_model=EffectivenessRead, status_code=201)
    def evaluate(request: Request, command: EvaluateEffectiveness, maintenance_id: int = Path(gt=0, le=2147483647)):
        # 201 acknowledges an immutable evaluation, including an explicit abstention;
        # only outcome determines business effectiveness, never the HTTP status.
        return call(request, maintenance_id, command=command)

    @router.get('/{maintenance_id}/effectiveness', response_model=EffectivenessPage)
    def history(request: Request, maintenance_id: int = Path(gt=0, le=2147483647), page: int = Query(1, ge=1, le=1000000)):
        return call(request, maintenance_id, page=page, history=True)

    @router.get('/{maintenance_id}/effectiveness/{evaluation_id}', response_model=EffectivenessRead)
    def detail(request: Request, maintenance_id: int = Path(gt=0, le=2147483647), evaluation_id: int = Path(gt=0, le=2147483647)):
        return call(request, maintenance_id, evaluation_id=evaluation_id)

    return router
