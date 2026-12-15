from fastapi import APIRouter, Request, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.services import analytics

def create_analytics_router(*,runtime,profile):
    router=APIRouter()
    @router.get('/api/v1/analytics')
    def read(request:Request):
        try:
            if (request.url.scheme+'://'+request.url.netloc!=profile.origin
                or request.headers.getlist('origin') not in ([],[profile.origin])
                or request.headers.getlist('sec-fetch-site') not in ([],['same-origin'])
                or len(request.headers.getlist('x-company-id'))!=1
                or any(len(request.query_params.getlist(k))!=1 for k in request.query_params)):raise CallerForbidden()
            if (getattr(request.app.state,'b2b_auth_runtime',None) is not runtime or getattr(request.app.state,'sql_runtime',None) is not runtime.sql
                or getattr(request.app.state,'b2b_runtime',None) is not None):raise CallerProviderUnavailable()
            company=positive(request.headers['x-company-id']);reference=session_reference_from_request(request)
            profile.check(runtime.sql)
            with runtime.authorized_company_read(reference=reference,company_id=company,permissions=analytics.READ) as db:
                result=analytics.read(db,company,dict(request.query_params),runtime.clock())
            return JSONResponse(jsonable_encoder(result),headers=HEADERS)
        except Exception as error:
            public=error if isinstance(error,HTTPException) else security_error(error)
            return JSONResponse({'detail':public.detail},status_code=public.status_code,headers=HEADERS)
    return router
