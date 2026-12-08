"""Professional-only equipment-scoped R102 history; no legacy global CRUD."""
from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from app.api.b2b import security_error
from app.core.caller_session import CallerForbidden
from app.schemas.r102_record import RecordRequest, RecordRead, RecordResult
from app.schemas.pagination import Page
from app.services.r102_history import R102HistoryService, RecordConflict
from app.services.r102_tracking import R102TrackingService
from app.schemas.r102_tracking import TrackingRead, TrackingCommand
from app.services.r102_intervention import R102InterventionService
from app.schemas.r102_intervention import InterventionCreate,InterventionView


def create_r102_history_router(*, runtime, admission, origin):
    router = APIRouter(prefix='/api/v1/equipments', tags=['R102'])
    service = R102HistoryService(runtime)
    tracking = R102TrackingService(runtime)
    interventions = R102InterventionService(runtime)

    def call(request, operation, *, allowed=()):
        try:
            reference, company = admission(request)
            if (set(request.query_params) - set(allowed)
                    or any(len(request.query_params.getlist(k)) != 1 for k in request.query_params)):
                raise CallerForbidden()
            return operation(reference, company)
        except HTTPException:
            raise
        except RecordConflict as error:
            raise HTTPException(409, str(error)) from None
        except LookupError:
            raise HTTPException(404, 'R102_NOT_FOUND') from None
        except Exception as error:
            raise security_error(error) from None

    @router.post('/{equipment_id}/r102-recommendations', response_model=RecordResult)
    def record(request: Request, response: Response, data: RecordRequest, equipment_id: int = Path(gt=0)):
        def save(reference, company):
            if request.headers.getlist('origin') != [origin]:
                raise CallerForbidden()
            result = service.record(reference=reference, equipment_id=equipment_id, company_id=company, request=data)
            response.status_code = 201 if result.created else 200
            return result
        return call(request, save)

    @router.get('/{equipment_id}/r102-recommendations', response_model=Page[RecordRead])
    def history(request: Request, equipment_id: int = Path(gt=0),
                page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
        return call(request, lambda ref, company: service.read(reference=ref, company_id=company,
            equipment_id=equipment_id, page=page, page_size=page_size), allowed=('page', 'page_size'))

    @router.get('/{equipment_id}/r102-recommendations/{record_id}', response_model=RecordRead)
    def detail(request: Request, equipment_id: int = Path(gt=0), record_id: int = Path(gt=0)):
        return call(request, lambda ref, company: service.read(reference=ref, company_id=company,
            equipment_id=equipment_id, record_id=record_id))

    @router.get('/{equipment_id}/r102-recommendations/{record_id}/tracking', response_model=TrackingRead)
    def tracking_read(request: Request, equipment_id: int = Path(gt=0), record_id: int = Path(gt=0)):
        return call(request, lambda ref, company: tracking.execute(reference=ref, company_id=company,
            equipment_id=equipment_id, record_id=record_id))

    @router.post('/{equipment_id}/r102-recommendations/{record_id}/tracking', response_model=TrackingRead)
    def take_ownership(request: Request, data: TrackingCommand, equipment_id: int = Path(gt=0), record_id: int = Path(gt=0)):
        def take(ref, company):
            if request.headers.getlist('origin') != [origin]:
                raise CallerForbidden()
            return tracking.execute(reference=ref, company_id=company, equipment_id=equipment_id,
                record_id=record_id, command=data)
        return call(request, take)

    @router.get('/{equipment_id}/r102-recommendations/{record_id}/maintenance',response_model=InterventionView)
    def intervention_read(request:Request,equipment_id:int=Path(gt=0),record_id:int=Path(gt=0)):
        return call(request,lambda ref,company:interventions.execute(reference=ref,company_id=company,
            equipment_id=equipment_id,record_id=record_id))

    @router.post('/{equipment_id}/r102-recommendations/{record_id}/maintenance',response_model=InterventionView,status_code=201)
    def intervention_create(request:Request,data:InterventionCreate,equipment_id:int=Path(gt=0),record_id:int=Path(gt=0)):
        def create(ref,company):
            if request.headers.getlist('origin')!=[origin]:raise CallerForbidden()
            return interventions.execute(reference=ref,company_id=company,equipment_id=equipment_id,record_id=record_id,command=data)
        return call(request,create)

    return router
