"""Dedicated DEV professional create/PATCH routes; legacy CRUD stays unmounted."""
import re

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.exc import DBAPIError

from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.core.enums import SensorStatus
from app.schemas.sensor import SensorCreate, SensorUpdate, SensorName, SensorCode
from app.services.sensor_errors import SensorWriteError, concurrent_write, unconfirmed_write

CAPABILITIES = '/api/v1/sensors/write-capabilities'


def write_path(method, path):
    return method == 'POST' and path == '/api/v1/sensors' or method == 'PATCH' and re.fullmatch(r'/api/v1/sensors/[1-9][0-9]*', path) is not None


class ProfessionalSensorCreate(SensorCreate):
    model_config = ConfigDict(extra='forbid')


class ProfessionalSensorPatch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: SensorName = Field(default=None)
    code: SensorCode = Field(default=None)
    status: SensorStatus = Field(default=None)
    description: str | None = None

    @field_validator('name', 'code', 'status', mode='before')
    @classmethod
    def nonnull(cls, value):
        return SensorUpdate.reject_explicit_null(value)


def create_sensor_write_router(*, runtime, profile, service):
    router = APIRouter()

    def run(request, data=None, identifier=None):
        try:
            if (request.url.scheme + '://' + request.url.netloc != profile.origin
                    or request.headers.getlist('origin') not in (([], [profile.origin]) if data is None else ([profile.origin],))
                    or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                    or len(request.headers.getlist('x-company-id')) != 1 or request.query_params):
                raise CallerForbidden()
            if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                    or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                    or getattr(request.app.state, 'sensor_write_service', None) is not service
                    or getattr(request.app.state, 'b2b_runtime', None) is not None):
                raise CallerProviderUnavailable()
            reference = session_reference_from_request(request)
            company = positive(request.headers['x-company-id'])
            profile.check(runtime.sql)
            if data is None:
                result = service.capabilities(reference, company)
            else:
                versions = request.headers.getlist('if-match')
                if len(versions) > 1:
                    raise CallerForbidden()
                version = versions[0] if versions else None
                result = service.write(reference=reference, company=company, data=data, sensor_id=identifier, version=version)
            return JSONResponse(result, status_code=201 if data is not None and identifier is None else 200, headers=HEADERS)
        except SensorWriteError as error:
            return JSONResponse({'detail': error.detail()}, status_code=error.status, headers=HEADERS)
        except DBAPIError as error:
            state = getattr(error.orig, 'sqlstate', None) or getattr(error.orig, 'pgcode', None)
            public = concurrent_write() if state in ('40001','40P01','55P03') else unconfirmed_write()
            return JSONResponse({'detail': public.detail()}, status_code=public.status, headers=HEADERS)
        except HTTPException as error:
            return JSONResponse({'detail': error.detail}, status_code=error.status_code, headers=HEADERS)
        except Exception as error:
            public = security_error(error)
            return JSONResponse({'detail': public.detail}, status_code=public.status_code, headers=HEADERS)

    @router.get(CAPABILITIES)
    def capabilities(request: Request):
        return run(request)

    @router.post('/api/v1/sensors')
    def create(request: Request, data: ProfessionalSensorCreate):
        return run(request, data)

    @router.patch('/api/v1/sensors/{sensor_id}')
    def update(request: Request, sensor_id: int, data: ProfessionalSensorPatch):
        if sensor_id <= 0:
            raise HTTPException(422, 'Invalid resource')
        return run(request, data, sensor_id)

    return router
