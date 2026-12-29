from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.pagination import Page
from app.schemas.measurement import (
    MeasurementCreate,
    MeasurementRead,
    MeasurementUpdate,
)
from app.services.measurement_service import MeasurementService
from app.core.enums import MeasurementQuality
from app.services.measurement_period import MeasurementTimeError
from app.services.measurement_numeric import MeasurementNumericReadError, numeric_validation_error


class MeasurementRoute(APIRoute):
    def get_route_handler(self):
        original = super().get_route_handler()
        async def safe_measurement_response(request):
            try:
                return await original(request)
            except RequestValidationError as error:
                # JSON errors must not try to serialize rejected NaN/Infinity or
                # echo arbitrary submitted values/exception contexts.
                errors = [{key: item[key] for key in ('loc','type','msg') if key in item}
                    for item in error.errors()]
                for item in errors:
                    if item['type'] == 'missing':
                        item['msg'] = 'Ce champ est obligatoire ; fournissez une valeur non nulle.'
                    elif item['loc'][-1] in ('sensor_id', 'measurement_id') and item['type'] in ('greater_than','int_type','int_parsing'):
                        item['msg'] = 'Un identifiant entier strictement positif est requis.'
                return JSONResponse({'detail':errors},status_code=422)
            except ResponseValidationError as error:
                if not numeric_validation_error(error):
                    raise
                public = MeasurementNumericReadError()
                return JSONResponse({'detail':public.detail()},status_code=public.status)
        return safe_measurement_response


router = APIRouter(
    prefix="/measurements",
    tags=["Measurements"],
    route_class=MeasurementRoute,
)


@router.get(
    "",
    response_model=Page[MeasurementRead],
)
def get_measurements(
    page: int = Query(
        default=1,
        ge=1,
    ),
    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    sensor_id: int | None = Query(
        default=None,
        ge=1,
    ),
    quality: MeasurementQuality | None = Query(
        default=None,
    ),
    start_time: str | None = Query(
        default=None,
    ),
    end_time: str | None = Query(
        default=None,
    ),
    db: Session = Depends(get_db),
):
    service = MeasurementService(db)

    try:
        return service.get_paginated(
            page=page,
            page_size=page_size,
            sensor_id=sensor_id,
            quality=quality,
            start_time=start_time,
            end_time=end_time,
        )

    except MeasurementTimeError as exc:
        raise HTTPException(exc.status, exc.detail()) from None
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.get(
    "/sensor/{sensor_id}",
    response_model=list[MeasurementRead],
)
def get_measurements_by_sensor(
    sensor_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    service = MeasurementService(db)

    try:
        return service.get_by_sensor_id(sensor_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.get(
    "/sensor/{sensor_id}/period",
    response_model=list[MeasurementRead],
)
def get_measurements_by_period(
    sensor_id: Annotated[int, Path(gt=0)],
    start_time: str = Query(...),
    end_time: str = Query(...),
    db: Session = Depends(get_db),
):
    service = MeasurementService(db)

    try:
        return service.get_by_sensor_and_period(
            sensor_id,
            start_time,
            end_time,
        )

    except MeasurementTimeError as exc:
        raise HTTPException(exc.status, exc.detail()) from None
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.get(
    "/{measurement_id}",
    response_model=MeasurementRead,
)
def get_measurement(
    measurement_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    service = MeasurementService(db)

    measurement = service.get_by_id(measurement_id)

    if not measurement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Measurement not found",
        )

    return measurement


@router.post(
    "",
    response_model=MeasurementRead,
    status_code=status.HTTP_201_CREATED,
)
def create_measurement(
    data: MeasurementCreate,
    db: Session = Depends(get_db),
):
    service = MeasurementService(db)

    try:
        return service.create(data)

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.patch(
    "/{measurement_id}",
    response_model=MeasurementRead,
)
def update_measurement(
    measurement_id: Annotated[int, Path(gt=0)],
    data: MeasurementUpdate,
    db: Session = Depends(get_db),
):
    service = MeasurementService(db)

    measurement = service.get_by_id(measurement_id)

    if not measurement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Measurement not found",
        )

    try:
        return service.update(measurement, data)

    except ValueError as exc:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )


@router.delete(
    "/{measurement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_measurement(
    measurement_id: Annotated[int, Path(gt=0)],
    db: Session = Depends(get_db),
):
    service = MeasurementService(db)

    measurement = service.get_by_id(measurement_id)

    if not measurement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Measurement not found",
        )

    service.delete(measurement)
