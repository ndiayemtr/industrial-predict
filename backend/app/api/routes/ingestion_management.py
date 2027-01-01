"""Browser-only management; technical admission endpoints remain separate."""
from fastapi import APIRouter, Request, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import Field
from typing import Literal, Annotated
from sqlalchemy.exc import DBAPIError
from app.api.b2b import session_reference_from_request,security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.company_user_permissions import PrivateValidationRoute
from app.api.routes.professional_business import positive
from app.schemas.ingestion import SourceCommand,StrictContract
from app.services.ingestion import IngestionError
from app.core.caller_session import CallerForbidden,CallerProviderUnavailable


class SourceAction(StrictContract):
    expected_version:Annotated[int,Field(gt=0)]
    confirmed:Literal[True]


def create_ingestion_management_router(*,runtime,profile,service):
    router=APIRouter(prefix='/api/v1/ingestion-management',tags=['Ingestion management'],route_class=PrivateValidationRoute)
    def call(request,kind,sid=None,action=None,command=None):
        try:
            if (request.url.scheme+'://'+request.url.netloc!=profile.origin
                or request.headers.getlist('origin') not in ([],[profile.origin])
                or request.headers.getlist('sec-fetch-site') not in ([],['same-origin'])
                or len(request.headers.getlist('x-company-id'))!=1
                or action and request.headers.getlist('origin')!=[profile.origin]):raise CallerForbidden()
            if (getattr(request.app.state,'b2b_auth_runtime',None) is not runtime
                or getattr(request.app.state,'ingestion_management_service',None) is not service):raise CallerProviderUnavailable()
            if any(len(request.query_params.getlist(k))!=1 for k in request.query_params) or action and request.query_params:raise CallerForbidden()
            profile.check(runtime.sql)
            reference=session_reference_from_request(request);company=positive(request.headers['x-company-id'])
            if action:
                value=service.write(reference,company,action,command=command if action=='create' else None,sid=sid,
                    expected=command.expected_version if action!='create' else None)
            else:value=service.read(reference,company,kind,dict(request.query_params),sid=sid)
            return JSONResponse(jsonable_encoder(value),headers=HEADERS)
        except HTTPException as error:
            return JSONResponse({'detail':error.detail},status_code=error.status_code,headers={**HEADERS,**(error.headers or {})})
        except IngestionError as error:return JSONResponse({'detail':error.detail},status_code=error.status,headers=HEADERS)
        except DBAPIError as error:
            code=getattr(getattr(error,'orig',None),'sqlstate',None)
            status=403 if code=='42501' else 409 if code in ('40001','40P01','55P03','23505') else 503
            return JSONResponse({'detail':'INGESTION_MANAGEMENT_REJECTED'},status_code=status,headers=HEADERS)
        except Exception as error:
            public=security_error(error)
            return JSONResponse({'detail':public.detail},status_code=public.status_code,headers=HEADERS)
    @router.get('/sources')
    def sources(request:Request):return call(request,'sources')
    @router.get('/sources/{source_id}')
    def source(request:Request,source_id:str):return call(request,'sources',source_id)
    @router.post('/sources')
    def create(request:Request,command:SourceCommand):return call(request,'sources',action='create',command=command)
    @router.post('/sources/{source_id}/rotate')
    def rotate(request:Request,source_id:str,command:SourceAction):return call(request,'sources',source_id,action='rotate',command=command)
    @router.post('/sources/{source_id}/revoke')
    def revoke(request:Request,source_id:str,command:SourceAction):return call(request,'sources',source_id,action='revoke',command=command)
    @router.get('/batches')
    def batches(request:Request):return call(request,'batches')
    @router.get('/batches/{batch_id}')
    def batch(request:Request,batch_id:str):return call(request,'batches',batch_id)
    @router.get('/refusals')
    def refusals(request:Request):return call(request,'refusals')
    @router.get('/refusals/{refusal_id}')
    def refusal(request:Request,refusal_id:str):return call(request,'refusals',refusal_id)
    @router.get('/catalogue')
    def catalogue(request:Request):return call(request,'catalogue')
    @router.get('/measurements/{measurement_id}/provenance')
    def provenance(request:Request,measurement_id:int):return call(request,'measurement-provenance',measurement_id)
    from app.api.routes.ingestion_csv import create_csv_router
    router.include_router(create_csv_router(runtime=runtime,profile=profile,management=service))
    return router
