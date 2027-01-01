"""Machine-only REST admission, independent of browser session credentials."""
import anyio
from uuid import UUID
from fastapi import APIRouter, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError
from starlette.concurrency import run_in_threadpool
from app.api.routes.b2b_login import HEADERS
from app.schemas.ingestion import BatchCommand, parse_json
from app.services.ingestion import IngestionError


def create_ingestion_router(*, service, profile):
    router = APIRouter(prefix='/api/v1/ingestion', tags=['Ingestion'])

    async def call(request, batch_id=None):
        token = None
        try:
            if (request.url.scheme + '://' + request.url.netloc != profile.origin
                    or request.url.scheme != 'https' or request.query_params
                    or request.headers.getlist('origin') or request.headers.getlist('cookie')
                    or request.headers.getlist('sec-fetch-site')
                    or request.headers.getlist('x-company-id')):
                raise IngestionError(403, 'INGESTION_MACHINE_CHANNEL_REQUIRED')
            if getattr(request.app.state, 'ingestion_service', None) is not service:
                raise IngestionError(503, 'INGESTION_RUNTIME_UNAVAILABLE')
            headers = request.headers.getlist('authorization')
            if len(headers) != 1 or not headers[0].startswith('Bearer '):
                raise IngestionError(401, 'INGESTION_UNAUTHENTICATED')
            token = headers[0][7:]
            if batch_id is not None:
                try:
                    if str(UUID(batch_id)) != batch_id:
                        raise ValueError()
                except ValueError:
                    raise IngestionError(404, 'INGESTION_BATCH_UNAVAILABLE') from None
                result = await run_in_threadpool(service.receipt, token, batch_id)
                return JSONResponse(jsonable_encoder(result), headers=HEADERS)
            if request.headers.getlist('content-type') != ['application/json'] or request.headers.get('content-encoding'):
                raise IngestionError(415, 'INGESTION_JSON_REQUIRED')
            raw = bytearray()
            try:
                with anyio.fail_after(10):
                    async for chunk in request.stream():
                        if len(raw) + len(chunk) > 1048576:
                            raise IngestionError(413, 'INGESTION_BODY_LIMIT')
                        raw.extend(chunk)
            except TimeoutError:
                raise IngestionError(408, 'INGESTION_BODY_TIMEOUT') from None
            try:
                command = BatchCommand.model_validate(parse_json(bytes(raw)))
            except ValidationError as error:
                public = IngestionError(422, 'INGESTION_CONTRACT_INVALID')
                errors = error.errors(include_url=False, include_context=False, include_input=False)
                public.detail.update(total_errors=len(errors), errors=[dict(location=list(x['loc']), code=x['type']) for x in errors[:20]])
                raise public from None
            except (ValueError, UnicodeError, RecursionError):
                raise IngestionError(422, 'INGESTION_CONTRACT_INVALID') from None
            result, replay = await run_in_threadpool(service.admit, token, command, len(raw))
            return JSONResponse(jsonable_encoder(result), status_code=200 if replay else 201, headers=HEADERS)
        except IngestionError as error:
            if batch_id is None and token:
                from app.services.ingestion_refusals import record_api
                await run_in_threadpool(record_api, service, token, error.status, error.detail)
            return JSONResponse({'detail': error.detail}, status_code=error.status, headers=HEADERS)
        except DBAPIError as error:
            code = getattr(getattr(error, 'orig', None), 'sqlstate', None)
            conflict = code in ('40001', '40P01', '55P03', '23505')
            public = IngestionError(409 if conflict else 503, 'INGESTION_CONFLICT' if conflict else 'INGESTION_STORAGE_UNAVAILABLE')
            if batch_id is None and token:
                from app.services.ingestion_refusals import record_api
                await run_in_threadpool(record_api, service, token, public.status, public.detail)
            return JSONResponse({'detail': public.detail}, status_code=public.status, headers=HEADERS)
        except Exception:
            public = IngestionError(503, 'INGESTION_UNAVAILABLE')
            if batch_id is None and token:
                from app.services.ingestion_refusals import record_api
                await run_in_threadpool(record_api, service, token, public.status, public.detail)
            return JSONResponse({'detail': public.detail}, status_code=503, headers=HEADERS)

    @router.post('/batches', status_code=201)
    async def admit(request: Request):
        return await call(request)

    @router.get('/batches/{batch_id}')
    async def receipt(request: Request, batch_id: str):
        return await call(request, batch_id)

    return router
