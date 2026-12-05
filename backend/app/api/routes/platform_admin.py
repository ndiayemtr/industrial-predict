"""Optional platform routes in the SAME qualified local-auth application."""
import json
from fastapi import APIRouter,Request,Query,Path,HTTPException
from fastapi.responses import JSONResponse,Response
from starlette.concurrency import run_in_threadpool
from app.api.b2b import session_reference_from_request,security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.company_user_permissions import PrivateValidationRoute
from app.core.caller_session import CallerForbidden,CallerProviderUnavailable
from app.application_session_store import SessionStoreRejected
from app.local_auth import LoginLimited
from app.schemas.company_permissions import PermissionPatchRequest
from app.services.platform_admin import PlatformService,PlatformError

def create_platform_router(*,runtime,profile,login):
    router=APIRouter(prefix='/api/v1/platform',route_class=PrivateValidationRoute)
    service=PlatformService(runtime)
    def admit(request,*,auth=True,query=False):
        if (request.url.scheme+'://'+request.url.netloc!=profile.origin
            or request.headers.getlist('origin') not in ([],[profile.origin])
            or request.headers.getlist('sec-fetch-site') not in ([],['same-origin'])
            or request.headers.getlist('x-company-id') or not query and request.query_params
            or request.method=='POST' and request.headers.getlist('origin')!=[profile.origin]
            or request.method=='PATCH' and request.headers.getlist('origin')!=[profile.origin]):raise CallerForbidden()
        if getattr(request.app.state,'b2b_auth_runtime',None) is not runtime or getattr(request.app.state,'sql_runtime',None) is not runtime.sql:raise CallerProviderUnavailable()
        profile.check(runtime.sql);login.check()
        return session_reference_from_request(request) if auth else None
    def respond(operation):
        try:return JSONResponse(operation(),headers=HEADERS)
        except HTTPException as e:return JSONResponse({'detail':e.detail},status_code=e.status_code,headers={**HEADERS,**(e.headers or {})})
        except PlatformError as e:return JSONResponse({'detail':e.code},status_code=e.status,headers=HEADERS)
        except Exception as e:
            public=security_error(e);return JSONResponse({'detail':public.detail},status_code=public.status_code,headers=HEADERS)
    @router.get('/readiness')
    def readiness(request:Request):
        return respond(lambda:(admit(request,auth=False),{'profile':'platform-admin','status':'ready'})[1])
    @router.post('/auth/login')
    async def authenticate(request:Request):
        try:
            await run_in_threadpool(admit,request,auth=False)
            if request.headers.getlist('authorization') or request.headers.get('content-type','').split(';')[0].strip().lower()!='application/json':raise ValueError()
            body=bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body)>4096:raise ValueError()
            def unique(pairs):
                result={}
                for k,v in pairs:
                    if k in result:raise ValueError()
                    result[k]=v
                return result
            data=json.loads(body,object_pairs_hook=unique);body.clear()
            if type(data) is not dict or set(data)!={'email','password'} or not all(type(v) is str for v in data.values()) or request.client is None:raise ValueError()
            issued=await run_in_threadpool(login.login,email=data['email'],password=data['password'],peer=request.client.host);data.clear()
            return JSONResponse(dict(token_type='Bearer',session_token=issued.secret,absolute_expires_at=issued.record.absolute_expires_at.isoformat()),headers=HEADERS)
        except LoginLimited:return JSONResponse({'detail':'PLATFORM_LOGIN_LIMITED'},status_code=429,headers=HEADERS)
        except (ValueError,CallerForbidden,SessionStoreRejected):return JSONResponse({'detail':'PLATFORM_LOGIN_DENIED'},status_code=401,headers=HEADERS)
        except Exception:return JSONResponse({'detail':'PLATFORM_UNAVAILABLE'},status_code=503,headers=HEADERS)
    @router.post('/auth/logout')
    def logout(request:Request):
        result=respond(lambda:(runtime.logout(reference=admit(request)),{})[1])
        return Response(status_code=204,headers=HEADERS) if result.status_code==200 else result
    @router.get('/profile')
    def who(request:Request):return respond(lambda:service.profile(admit(request)))
    def read(request,company=None,target=None,page=1):
        def operation():
            ref=admit(request,query=True)
            if target is not None and request.query_params or set(request.query_params)-{'page'} or any(len(request.query_params.getlist(k))!=1 for k in request.query_params):raise CallerForbidden()
            return service.read(ref,company_id=company,target_id=target,page=page)
        return respond(operation)
    @router.get('/companies')
    def companies(request:Request,page:int=Query(1,ge=1,le=2147483647)):return read(request,page=page)
    @router.get('/companies/{company}/administrators')
    def admins(request:Request,company:int=Path(gt=0,le=2147483647),page:int=Query(1,ge=1,le=2147483647)):return read(request,company=company,page=page)
    @router.get('/companies/{company}/administrators/{target}/permissions')
    def detail(request:Request,company:int=Path(gt=0,le=2147483647),target:int=Path(gt=0,le=2147483647)):return read(request,company=company,target=target)
    @router.patch('/companies/{company}/administrators/{target}/permissions')
    def patch(request:Request,data:PermissionPatchRequest,company:int=Path(gt=0,le=2147483647),target:int=Path(gt=0,le=2147483647)):
        def operation():
            ref=admit(request);values=request.headers.getlist('if-match')
            if len(values)>1:raise PlatformError(422,'PLATFORM_INVALID_PRECONDITION')
            return service.patch(ref,company_id=company,target_id=target,request=data,etag=values[0] if values else None)
        return respond(operation)
    return router
