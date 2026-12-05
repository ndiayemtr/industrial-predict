"""Explicit AUTH-MVP prediction reads and non-persisting P101 adapter only."""
from datetime import datetime

from fastapi import APIRouter, HTTPException, Path, Query, Request

from app.api.b2b import security_error, session_reference_from_request
from app.api.routes.b2b_login import HEADERS
from app.api.routes.p101_analysis import create_p101_analysis_router
from app.api.routes.professional_business import positive
from app.b2b_runtime import B2BRouteRuntime
from app.core.b2b_browser import BrowserAuthProfile
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable, CallerUnauthenticated
from app.core.authorization import Permission
from app.core.enums import PredictionType
from app.schemas.pagination import Page
from app.schemas.prediction_record import PredictionRecordRead
from app.services.prediction_service import PredictionService
from app.api.routes.r102_history import create_r102_history_router


def create_professional_predictions_router(*, runtime, profile):
    if type(runtime) is not B2BRouteRuntime or type(profile) is not BrowserAuthProfile:
        raise ValueError('PROFESSIONAL_PREDICTIONS_RUNTIME_REQUIRED')
    router = APIRouter()

    def admission(request):
        if (request.url.scheme + '://' + request.url.netloc != profile.origin
                or request.headers.getlist('origin') not in ([], [profile.origin])
                or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                or len(request.headers.getlist('x-company-id')) != 1):
            raise CallerForbidden()
        if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                or getattr(request.app.state, 'b2b_runtime', None) is not None):
            raise CallerProviderUnavailable()
        reference = session_reference_from_request(request)
        company = positive(request.headers['x-company-id'])
        profile.check(runtime.sql)
        return reference, company

    def analysis_guard(request, data):
        if (request.query_params or request.headers.getlist('origin') != [profile.origin]
                or request.headers.getlist('x-company-id') != [str(data.company_id)]):
            raise CallerForbidden()

    def analysis_session(request):
        return admission(request)[0]

    router.include_router(create_p101_analysis_router(service=runtime,
        session_resolver=analysis_session, request_guard=analysis_guard), prefix='/api/v1')
    router.include_router(create_r102_history_router(runtime=runtime, admission=admission, origin=profile.origin))

    @router.get('/api/v1/equipments/{equipment_id}/predictions', response_model=Page[PredictionRecordRead])
    def history(request: Request, equipment_id: int = Path(gt=0),
                page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                prediction_type: PredictionType | None = None,
                level: str | None = Query(None, min_length=1, max_length=50),
                is_alert: bool | None = None, start_time: datetime | None = None,
                end_time: datetime | None = None):
        try:
            reference, company = admission(request)
            allowed = {'page', 'page_size', 'prediction_type', 'level', 'is_alert', 'start_time', 'end_time'}
            if (set(request.query_params) - allowed
                    or any(len(request.query_params.getlist(key)) != 1 for key in request.query_params)):
                raise CallerForbidden()
            if (any(value is not None and value.utcoffset() is None for value in (start_time, end_time))
                    or (start_time is not None and end_time is not None and start_time > end_time)):
                raise HTTPException(422, 'INVALID_PREDICTION_PERIOD')
            # authorized_equipment checks the existing predictions:read grant.
            with runtime.authorized_equipment(reference=reference, equipment_id=equipment_id,
                    permissions=(Permission.PREDICTIONS_READ,)) as (db, scope):
                if scope.company_id != company:
                    raise CallerForbidden()
                result = PredictionService(db).get_paginated(equipment_id=equipment_id,
                    page=page, page_size=page_size,
                    prediction_type=prediction_type.value if prediction_type else None,
                    level=level, is_alert=is_alert, start_time=start_time, end_time=end_time,
                    read_columns=tuple(PredictionRecordRead.model_fields))
                # The professional read contract does not require the opt-in P101
                # persistence column. Materialize it while the session is open.
                return Page[PredictionRecordRead].model_validate(result, from_attributes=True)
        except HTTPException:
            raise
        except (CallerForbidden, CallerUnauthenticated, CallerProviderUnavailable) as error:
            raise security_error(error) from None
        except LookupError:
            raise HTTPException(404, 'PREDICTIONS_NOT_FOUND', headers=HEADERS) from None
        except ValueError:
            raise HTTPException(422, 'INVALID_PREDICTION_FILTERS', headers=HEADERS) from None
        except Exception as error:
            raise security_error(error) from None

    return router
