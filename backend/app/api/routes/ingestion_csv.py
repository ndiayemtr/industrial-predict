"""Professional CSV transport: bounded JSON/base64 file, never multipart spooling."""
import anyio
from fastapi import APIRouter, Request, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError
from starlette.concurrency import run_in_threadpool
from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.services.ingestion import IngestionError
from app.services.ingestion_csv import CsvCommand, CsvIngestionService
from app.schemas.ingestion import parse_json
from app.core.caller_session import CallerForbidden


def create_csv_router(*, runtime, profile, management):
    router = APIRouter(prefix='/csv', tags=['CSV ingestion'])
    service = CsvIngestionService(management)

    async def call(request, confirm):
        reference, company, command = None, None, None
        authorized = False
        try:
            if (request.url.scheme+'://'+request.url.netloc != profile.origin
                    or request.url.scheme != 'https' or request.query_params
                    or request.headers.getlist('origin') != [profile.origin]
                    or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                    or len(request.headers.getlist('x-company-id')) != 1
                    or getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                    or getattr(request.app.state, 'ingestion_management_service', None) is not management):
                raise CallerForbidden()
            reference = session_reference_from_request(request)
            company = positive(request.headers['x-company-id'])
            await run_in_threadpool(service.authorize, reference, company)
            authorized = True
            if request.headers.getlist('content-type') != ['application/json'] or request.headers.get('content-encoding'):
                raise IngestionError(415, 'CSV_JSON_ENVELOPE_REQUIRED')
            raw = bytearray()
            try:
                with anyio.fail_after(10):
                    async for chunk in request.stream():
                        if len(raw)+len(chunk) > 1400000:
                            raise IngestionError(413, 'CSV_ENVELOPE_LIMIT')
                        raw.extend(chunk)
            except TimeoutError:
                raise IngestionError(408, 'CSV_UPLOAD_TIMEOUT') from None
            try:
                command = CsvCommand.model_validate(parse_json(bytes(raw)))
            except (ValidationError, ValueError, UnicodeError, RecursionError):
                raise IngestionError(422, 'CSV_ENVELOPE_INVALID') from None
            result = await run_in_threadpool(service.execute, reference, company, command, confirm=confirm)
            if not confirm and result.get('total_errors'):
                from app.services.ingestion_refusals import record_csv
                diagnostic = IngestionError(422, 'CSV_VALIDATION_FAILED')
                diagnostic.detail.update(errors=result['errors'], total_errors=result['total_errors'])
                recorded = await run_in_threadpool(record_csv, management, reference, company, command, confirm, 422, diagnostic.detail)
                result['refusal_recorded'] = recorded is True
                result['refusal_id'] = diagnostic.detail['correlation_id'] if recorded else None
            # Existing professional transport expects 200. Result is returned only after commit.
            return JSONResponse(jsonable_encoder(result), headers=HEADERS)
        except IngestionError as error:
            if authorized:
                from app.services.ingestion_refusals import record_csv
                await run_in_threadpool(record_csv, management, reference, company, command, confirm, error.status, error.detail)
            return JSONResponse({'detail':error.detail}, status_code=error.status, headers=HEADERS)
        except DBAPIError as error:
            code = getattr(getattr(error, 'orig', None), 'sqlstate', None)
            public = IngestionError(409 if code in ('40001','40P01','55P03','23505') else 503, 'CSV_STORAGE_REJECTED')
            if authorized:
                from app.services.ingestion_refusals import record_csv
                await run_in_threadpool(record_csv, management, reference, company, command, confirm, public.status, public.detail)
            return JSONResponse({'detail':public.detail}, status_code=public.status, headers=HEADERS)
        except Exception as error:
            public = error if isinstance(error, HTTPException) else security_error(error)
            if authorized:
                from app.services.ingestion_refusals import record_csv
                diagnostic = IngestionError(public.status_code, 'INGESTION_PERMISSION_REQUIRED' if public.status_code == 403 else 'CSV_STORAGE_REJECTED')
                await run_in_threadpool(record_csv, management, reference, company, command, confirm, diagnostic.status, diagnostic.detail)
            return JSONResponse({'detail':public.detail}, status_code=public.status_code, headers=HEADERS)

    @router.post('/preview')
    async def preview(request: Request):return await call(request, False)

    @router.post('/confirm')
    async def confirm(request: Request):return await call(request, True)

    return router
