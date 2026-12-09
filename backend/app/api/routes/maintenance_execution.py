from fastapi import APIRouter,Request,HTTPException,Path,Query
from app.api.b2b import session_reference_from_request,security_error
from app.api.routes.professional_business import positive
from app.api.routes.b2b_login import HEADERS
from app.core.caller_session import CallerForbidden,CallerProviderUnavailable
from app.services.r102_history import RecordConflict
from app.services.maintenance_execution import MaintenanceExecutionService
from app.schemas.maintenance_execution import ExecutionCommand,ExecutionRead

def create_maintenance_execution_router(*,runtime,profile):
    router=APIRouter(prefix='/api/v1/maintenance',tags=['Maintenance execution']);service=MaintenanceExecutionService(runtime)
    def call(request,mid,command=None,page=None):
        try:
            if (request.url.scheme+'://'+request.url.netloc!=profile.origin
                or request.headers.getlist('origin') not in ([],[profile.origin])
                or request.headers.getlist('sec-fetch-site') not in ([],['same-origin'])
                or len(request.headers.getlist('x-company-id'))!=1):raise CallerForbidden()
            if command is not None and request.headers.getlist('origin')!=[profile.origin]:raise CallerForbidden()
            allowed={'page'} if page is not None else set()
            if set(request.query_params)-allowed or any(len(request.query_params.getlist(k))!=1 for k in request.query_params):raise CallerForbidden()
            if getattr(request.app.state,'b2b_auth_runtime',None) is not runtime or getattr(request.app.state,'sql_runtime',None) is not runtime.sql:raise CallerProviderUnavailable()
            reference=session_reference_from_request(request);company=positive(request.headers['x-company-id']);profile.check(runtime.sql)
            return service.execute(reference=reference,company_id=company,maintenance_id=mid,command=command,page=page)
        except HTTPException:raise
        except RecordConflict as e:raise HTTPException(409,str(e)) from None
        except LookupError:raise HTTPException(404,'MAINTENANCE_NOT_FOUND') from None
        except Exception as e:raise security_error(e) from None
    @router.get('/{maintenance_id}/execution',response_model=ExecutionRead)
    def read(request:Request,maintenance_id:int=Path(gt=0,le=2147483647)):
        return call(request,maintenance_id)
    @router.post('/{maintenance_id}/execution',response_model=ExecutionRead)
    def write(request:Request,command:ExecutionCommand,maintenance_id:int=Path(gt=0,le=2147483647)):
        return call(request,maintenance_id,command=command)
    @router.get('/{maintenance_id}/execution-assignees')
    def assignees(request:Request,maintenance_id:int=Path(gt=0,le=2147483647),page:int=Query(1,ge=1,le=1000000)):
        return call(request,maintenance_id,page=page)
    return router
