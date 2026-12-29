"""Existing business models/DTOs, session-authorized reads for the Angular shell.

Never mount legacy CRUD/get_db or choose an engine here. Every count/detail/list
uses a company predicate AFTER the existing professional permission check.
"""
from datetime import datetime
import re

from fastapi import APIRouter, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError

from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.b2b_runtime import B2BRouteRuntime
from app.core.authorization import Permission
from app.core.b2b_browser import BrowserAuthProfile
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable, CallerUnauthenticated
from app.models.company import Company
from app.models.site import Site
from app.models.equipment import Equipment
from app.models.sensor import Sensor
from app.models.measurement import Measurement
from app.models.maintenance_record import MaintenanceRecord
from app.schemas.company import CompanyRead, CompanyUpdate
from app.services.company_service import CompanyService
from app.schemas.site import SiteRead
from app.schemas.equipment import EquipmentRead
from app.schemas.sensor import SensorRead
from app.schemas.measurement import MeasurementRead
from app.schemas.maintenance import MaintenanceRead
from app.services.measurement_period import measurement_period, MeasurementTimeError
from app.services.measurement_numeric import measurement_document, MeasurementNumericReadError

RESOURCES = {
    'companies': (Company, CompanyRead, Permission.COMPANIES_READ),
    'sites': (Site, SiteRead, Permission.ASSETS_READ),
    'equipments': (Equipment, EquipmentRead, Permission.ASSETS_READ),
    'sensors': (Sensor, SensorRead, Permission.ASSETS_READ),
    'measurements': (Measurement, MeasurementRead, Permission.MEASUREMENTS_READ),
    'maintenance': (MaintenanceRecord, MaintenanceRead, Permission.ASSETS_READ),
}
BUSINESS_PATH = re.compile(r'/api/v1/(?:(companies|sites|equipments|sensors|measurements|maintenance|equipment-monitoring|predictive-insights)(/[1-9][0-9]*)?|dashboard)\Z')


def scoped(resource, company_id):
    model = RESOURCES[resource][0]
    statement = select(model)
    if resource == 'companies': return statement.where(Company.id == company_id)
    if resource == 'sites': return statement.where(Site.company_id == company_id)
    if resource == 'equipments': return statement.join(Site, Equipment.site_id == Site.id).where(Site.company_id == company_id)
    if resource in ('sensors', 'measurements'):
        if resource == 'measurements': statement = statement.join(Sensor, Measurement.sensor_id == Sensor.id)
        return statement.join(Equipment, Sensor.equipment_id == Equipment.id).join(Site, Equipment.site_id == Site.id).where(Site.company_id == company_id)
    return statement.join(Equipment, MaintenanceRecord.equipment_id == Equipment.id).join(Site, Equipment.site_id == Site.id).where(Site.company_id == company_id)


def positive(raw):
    if raw is None or not re.fullmatch('[1-9][0-9]*', raw) or int(raw) > 2147483647:
        raise CallerForbidden()
    return int(raw)


def read_business(db, resource, company_id, query, resource_id=None):
    model, schema, _ = RESOURCES[resource]
    statement = scoped(resource, company_id)
    if resource_id is not None:
        if query: raise CallerForbidden()
        row = db.execute(statement.where(model.id == resource_id)).scalar_one_or_none()
        if row is None: raise HTTPException(404, 'Resource unavailable in the active company')
        if resource == 'sensors':
            from app.services.sensor_write import sensor_document
            return sensor_document(row)
        if resource == 'measurements':
            return measurement_document(row)
        return schema.model_validate(row).model_dump(mode='json')
    allowed = {'page', 'page_size', 'search', 'company_id'}
    fields = {'equipments': ('site_id', 'status', 'criticality'), 'sites': (),
              'sensors': ('equipment_id', 'status'), 'companies': (),
              'measurements': ('sensor_id', 'quality', 'start_time', 'end_time'),
              'maintenance': ('equipment_id', 'maintenance_type', 'status', 'priority', 'start_time', 'end_time')}[resource]
    if set(query) - (allowed | set(fields)): raise CallerForbidden()
    if 'company_id' in query and positive(query['company_id']) != company_id: raise CallerForbidden()
    for field, parent in (('site_id', 'sites'), ('equipment_id', 'equipments'), ('sensor_id', 'sensors')):
        if field in query:
            parent_id = positive(query[field])
            parent_model = RESOURCES[parent][0]
            if db.execute(scoped(parent, company_id).where(parent_model.id == parent_id)).scalar_one_or_none() is None:
                raise CallerForbidden()
            statement = statement.where(getattr(model, field) == parent_id)
    for field in ('status', 'criticality', 'quality', 'maintenance_type', 'priority'):
        if field in query: statement = statement.where(getattr(model, field) == query[field])
    if 'search' in query:
        search = query['search']
        if not 1 <= len(search) <= 100: raise HTTPException(422, 'Invalid search')
        columns = [getattr(model, name) for name in ('name', 'code', 'title', 'description') if hasattr(model, name)]
        if columns: statement = statement.where(or_(*(column.ilike('%' + search.replace('\\','\\\\').replace('%','\\%').replace('_','\\_') + '%', escape='\\') for column in columns)))
    dates = {}
    if resource == 'measurements':
        try:
            lower, upper = measurement_period(query.get('start_time'), query.get('end_time'))
        except MeasurementTimeError as error:
            raise HTTPException(error.status, error.detail()) from None
        if lower is not None: dates['start_time'] = lower
        if upper is not None: dates['end_time'] = upper
    else:
        for field in ('start_time', 'end_time'):
            if field in query:
                try: dates[field] = datetime.fromisoformat(query[field].replace('Z', '+00:00'))
                except ValueError: raise HTTPException(422, 'Invalid period') from None
                if dates[field].utcoffset() is None: raise HTTPException(422, 'Timezone required')
        if len(dates) == 2 and dates['start_time'] >= dates['end_time']: raise HTTPException(422, 'Invalid period')
    clock = Measurement.timestamp if resource == 'measurements' else MaintenanceRecord.created_at
    if 'start_time' in dates: statement = statement.where(clock >= dates['start_time'])
    if 'end_time' in dates: statement = statement.where(clock < dates['end_time'])
    page, size = positive(query.get('page', '1')), positive(query.get('page_size', '20'))
    if size > 100: raise HTTPException(422, 'Page size exceeds 100')
    total = db.execute(select(func.count()).select_from(statement.subquery())).scalar_one()
    # Maintenance's documented order must apply before pagination, across all pages.
    order = ((model.created_at.desc(), model.id.desc()) if resource == 'maintenance'
        else (model.timestamp.desc(), model.id.desc()) if resource == 'measurements' else (model.id,))
    rows = db.execute(statement.order_by(*order).offset((page-1)*size).limit(size)).scalars().all()
    return {'items': [measurement_document(row) if resource == 'measurements'
                     else schema.model_validate(row).model_dump(mode='json') for row in rows],
            'total': total, 'page': page, 'page_size': size, 'pages': (total+size-1)//size}


def read_dashboard(db, company_id, query):
    # Keep the original Dashboard service, DTOs and parent-scope validation.
    required = {'company_id', 'start_time', 'end_time'}
    if (not required <= set(query) or set(query) - (required | {'site_id', 'equipment_id'})
            or positive(query['company_id']) != company_id):
        raise CallerForbidden()
    parents = {}
    for field, resource in (('site_id', 'sites'), ('equipment_id', 'equipments')):
        if field in query:
            identifier = positive(query[field])
            if db.execute(scoped(resource, company_id).where(RESOURCES[resource][0].id == identifier)).scalar_one_or_none() is None:
                raise CallerForbidden()
            parents[field] = identifier
    try:
        from app.services.dashboard_service import DashboardService
        return DashboardService(db).get_dashboard(company_id=company_id,
            start_time=datetime.fromisoformat(query['start_time'].replace('Z', '+00:00')),
            end_time=datetime.fromisoformat(query['end_time'].replace('Z', '+00:00')), **parents).model_dump(mode='json')
    except ValueError:
        raise HTTPException(400, 'INVALID_DASHBOARD_FILTERS') from None


def create_professional_business_router(*, runtime, profile):
    if type(runtime) is not B2BRouteRuntime or type(profile) is not BrowserAuthProfile:
        raise ValueError('PROFESSIONAL_BUSINESS_RUNTIME_REQUIRED')
    router = APIRouter()

    def response(request, resource, resource_id=None, update=None):
        try:
            if resource not in RESOURCES and resource not in ('dashboard', 'equipment-monitoring', 'predictive-insights'): raise HTTPException(404, 'Not found')
            if (request.url.scheme + '://' + request.url.netloc != profile.origin
                    or request.headers.getlist('origin') not in ([], [profile.origin])
                    or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                    or len(request.headers.getlist('x-company-id')) != 1): raise CallerForbidden()
            if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                    or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                    or getattr(request.app.state, 'b2b_runtime', None) is not None): raise CallerProviderUnavailable()
            reference = session_reference_from_request(request)
            company = positive(request.headers['x-company-id'])
            if any(len(request.query_params.getlist(key)) != 1 for key in request.query_params): raise CallerForbidden()
            profile.check(runtime.sql)
            if update is not None:
                if (resource != 'companies' or resource_id != company or request.query_params
                        or request.headers.getlist('origin') != [profile.origin]):
                    raise CallerForbidden()
                with runtime.authorized_company_update(reference=reference, company_id=company) as db:
                    row = db.execute(scoped('companies', company).with_for_update()).scalar_one_or_none()
                    if row is None:
                        raise HTTPException(404, 'Resource unavailable in the active company')
                    try:
                        row = CompanyService(db).update(row, update)
                    except (CallerUnauthenticated, CallerForbidden, CallerProviderUnavailable):
                        raise
                    except (ValueError, IntegrityError):
                        db.rollback()
                        raise HTTPException(409, 'Company code conflict') from None
                    result = CompanyRead.model_validate(row).model_dump(mode='json')
            elif resource == 'equipment-monitoring':
                from app.services.equipment_monitoring import READ, read_monitoring
                with runtime.authorized_company_read(reference=reference, company_id=company, permissions=READ) as db:
                    result = read_monitoring(db, company, dict(request.query_params), resource_id).model_dump(mode='json')
            elif resource == 'predictive-insights':
                from app.services.equipment_monitoring import READ
                from app.services.predictive_insights import read
                with runtime.authorized_company_read(reference=reference, company_id=company, permissions=READ) as db:
                    result = read(db, company, dict(request.query_params), resource_id).model_dump(mode='json')
            elif resource == 'dashboard':
                if resource_id is not None: raise HTTPException(404, 'Not found')
                with runtime.authorized_company_dashboard(reference=reference, company_id=company) as db:
                    result = read_dashboard(db, company, dict(request.query_params))
            else:
                with runtime.authorized_company_read(reference=reference, company_id=company,
                        permissions=(RESOURCES[resource][2],)) as db:
                    result = read_business(db, resource, company, dict(request.query_params), resource_id)
                    if resource == 'maintenance' and resource_id is not None:
                        from app.services.r102_history import READ
                        from app.services.r102_intervention import read_maintenance_origin
                        if runtime._allowed(runtime._caller(db, reference, runtime.clock()), company, READ):
                            result['r102_origin'] = read_maintenance_origin(db, company_id=company,
                                equipment_id=result['equipment_id'], maintenance_id=resource_id)
            return JSONResponse(jsonable_encoder(result), headers=HEADERS)
        except MeasurementNumericReadError as error:
            return JSONResponse({'detail':error.detail()},status_code=error.status,headers=HEADERS)
        except HTTPException as error:
            return JSONResponse({'detail': error.detail}, status_code=error.status_code, headers=HEADERS)
        except Exception as error:
            public = security_error(error)
            return JSONResponse({'detail': public.detail}, status_code=public.status_code, headers=HEADERS)

    @router.get('/api/v1/{resource}')
    def collection(request: Request, resource: str):
        return response(request, resource)

    @router.get('/api/v1/{resource}/{resource_id}')
    def detail(request: Request, resource: str, resource_id: int):
        if resource_id <= 0: return JSONResponse({'detail': 'Invalid resource'}, status_code=422, headers=HEADERS)
        return response(request, resource, resource_id)

    @router.patch('/api/v1/companies/{company_id}')
    def update_company(request: Request, company_id: int, data: CompanyUpdate):
        return response(request, 'companies', company_id, update=data)

    return router
