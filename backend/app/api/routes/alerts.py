from fastapi import APIRouter, Request, Path, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError, IntegrityError
from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.schemas.alerts import AcknowledgeCommand
from app.services import alerts


def create_alerts_router(*, runtime, profile):
    router=APIRouter(prefix='/api/v1/alerts',tags=['Alerts'])
    def call(request, identifier=None, command=None, indicators=False):
        try:
            if (request.url.scheme+'://'+request.url.netloc!=profile.origin
                or request.headers.getlist('origin') not in ([],[profile.origin])
                or request.headers.getlist('sec-fetch-site') not in ([],['same-origin'])
                or len(request.headers.getlist('x-company-id'))!=1): raise CallerForbidden()
            if command is not None and (request.headers.getlist('origin')!=[profile.origin] or request.query_params): raise CallerForbidden()
            if (getattr(request.app.state,'b2b_auth_runtime',None) is not runtime
                or getattr(request.app.state,'sql_runtime',None) is not runtime.sql
                or getattr(request.app.state,'b2b_runtime',None) is not None): raise CallerProviderUnavailable()
            if any(len(request.query_params.getlist(k))!=1 for k in request.query_params): raise CallerForbidden()
            reference=session_reference_from_request(request)
            company=positive(request.headers['x-company-id']);profile.check(runtime.sql)
            if command is None:
                with runtime.authorized_company_read(reference=reference,company_id=company,permissions=alerts.READ) as db:
                    result=alerts.read(db,company,dict(request.query_params),identifier,indicators)
            else:
                with runtime.authorized_alert_acknowledgement(reference=reference,company_id=company) as (db,actor):
                    alerts.acknowledge(db,company,identifier,actor,runtime.clock())
                    db.commit()
                with runtime.authorized_company_read(reference=reference,company_id=company,permissions=alerts.READ) as db:
                    result=alerts.read(db,company,{},identifier)
            return JSONResponse(jsonable_encoder(result),headers=HEADERS)
        except HTTPException as error:
            return JSONResponse({'detail':error.detail},status_code=error.status_code,headers=HEADERS)
        except (OperationalError,IntegrityError) as error:
            code=getattr(getattr(error,'orig',None),'sqlstate',None)
            return JSONResponse({'detail':'ALERT_CONFLICT' if code in ('40001','40P01','55P03','23505') else 'ALERT_STORAGE_UNAVAILABLE'},status_code=409 if code in ('40001','40P01','55P03','23505') else 503,headers=HEADERS)
        except Exception as error:
            public=security_error(error)
            return JSONResponse({'detail':public.detail},status_code=public.status_code,headers=HEADERS)
    @router.get('')
    def listing(request:Request): return call(request)
    @router.get('/indicators')
    def indicators(request:Request): return call(request,indicators=True)
    @router.get('/{alert_id}')
    def detail(request:Request,alert_id:int=Path(gt=0,le=2147483647)): return call(request,alert_id)
    @router.post('/{alert_id}/acknowledgement')
    def acknowledge(request:Request,command:AcknowledgeCommand,alert_id:int=Path(gt=0,le=2147483647)): return call(request,alert_id,command)
    return router
