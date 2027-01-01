"""Explicit local-only assembly over the professional session/authorization runtime.

No Google client, secret loader, transaction store, registration or engine is
created. The shared /me/logout/Dashboard routers are unchanged.
"""
from pathlib import Path
import json
import re

from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes.b2b_auth import create_b2b_auth_router
from app.api.routes.b2b_dashboard import create_b2b_dashboard_router
from app.api.routes.b2b_login import HEADERS
from app.api.routes.local_auth import install_local_auth
from app.api.routes.local_auth_paths import LOCAL_AUTH_PATHS
from app.api.routes.professional_business import BUSINESS_PATH, create_professional_business_router
from app.api.routes.professional_predictions import create_professional_predictions_router
from app.api.routes.professional_access import ACCESS_PATH, create_professional_access_router
from app.api.routes.company_users import COMPANY_USERS_PATH, create_company_users_router
from app.api.routes.company_user_access import USER_ACCESS_PATH, create_company_user_access_router
from app.api.routes.company_invitations import (INVITATION_PATH, ACCEPT_PATH, ACCEPT_READINESS, IDENTITY_PATH, REGISTER_PATH,
    create_company_invitations_router)
from app.b2b_runtime import create_route_runtime
from app.core.b2b_browser import BrowserAuthProfile, DIAGNOSTIC_PATHS
from app.core.b2b_dashboard import DASHBOARD_PATH
from app.core.caller_session import CallerProviderUnavailable
from app.local_auth import LocalPasswordLogin


def install_local_professional(app, *, sql, profile, build, locking='b2b', invitations=None,
                               provenance_verifier=None, permissions_management=False, platform_admin=False,
                               ingestion=False, ingestion_management=False, sensors_write=False):
    if type(sensors_write) is not bool or sensors_write and profile.origin != 'https://127.0.0.1:4443':
        raise ValueError('EXPLICIT_DEV_SENSOR_WRITES_REQUIRED')
    if type(ingestion_management) is not bool or ingestion_management and not ingestion:
        raise ValueError('EXPLICIT_INGESTION_MANAGEMENT_REQUIRED')
    if type(ingestion) is not bool:
        raise ValueError('EXPLICIT_INGESTION_REQUIRED')
    if type(platform_admin) is not bool or platform_admin and not permissions_management:
        raise ValueError('EXPLICIT_PLATFORM_STORAGE_REQUIRED')
    if type(permissions_management) is not bool:
        raise ValueError('EXPLICIT_PERMISSION_MANAGEMENT_REQUIRED')
    if (type(profile) is not BrowserAuthProfile or getattr(app.state, 'sql_runtime', None) is not sql
            or getattr(app.state, 'b2b_auth_runtime', None) is not None
            or getattr(app.state, 'b2b_runtime', None) is not None
            or any(getattr(route, 'path', None) not in DIAGNOSTIC_PATHS for route in app.routes)):
        raise ValueError('EXPLICIT_LOCAL_PROFESSIONAL_RUNTIME_REQUIRED')
    profile.check(sql)
    build = Path(build).resolve(strict=True)
    marker = json.loads((build / 'local-auth-profile.json').read_text(encoding='utf-8'))
    if marker != {'profile': 'local-auth', 'origin': profile.origin} or not (build / 'index.html').is_file():
        raise ValueError('LOCAL_PROFESSIONAL_BUILD_REQUIRED')
    runtime = create_route_runtime(sql=sql, locking=locking, provenance_verifier=provenance_verifier)
    # No discovery or startup migration. The existing launcher never sets this
    # opt-in; activation requires the separately approved composite SQL contract.
    if permissions_management:
        from app.permissions_management_activation import qualify
        from app.services.company_permissions import CompanyPermissionService
        from app.api.routes.company_user_permissions import create_company_user_permissions_router
        with sql.engine.connect() as connection:
            if qualify(connection) is not None:
                raise ValueError('PERMISSION_MANAGEMENT_QUALIFICATION_REJECTED')
        permission_service = CompanyPermissionService(runtime, qualification_guard=qualify)
        app.state.permission_management_service = permission_service
        app.include_router(create_company_user_permissions_router(runtime=runtime, profile=profile, service=permission_service))

    def google_disabled():
        # Used only by the old Google-readiness endpoint: never a fake secret.
        raise CallerProviderUnavailable()

    app.state.b2b_auth_runtime = runtime
    app.include_router(create_b2b_auth_router(runtime=runtime, profile=profile,
        client_secret_loader=google_disabled, dashboard_guard=profile.qualification_guard))
    app.include_router(create_b2b_dashboard_router(runtime=runtime, profile=profile,
        qualification_guard=profile.qualification_guard))
    app.include_router(create_professional_access_router(runtime=runtime, profile=profile))
    app.include_router(create_company_users_router(runtime=runtime, profile=profile))
    if invitations is not None and not callable(invitations):
        raise ValueError('INVITATION_SERVER_FACTORY_REQUIRED')
    login = LocalPasswordLogin(runtime=runtime, qualification_guard=profile.qualification_guard, enabled=True)
    invitation_binding = invitations(runtime, login) if invitations is not None else None
    app.include_router(create_company_invitations_router(runtime=runtime, profile=profile, binding=invitation_binding))
    app.include_router(create_company_user_access_router(runtime=runtime, profile=profile,
        invitations_installed=invitation_binding is not None, permissions_management_installed=permissions_management))
    app.include_router(create_professional_predictions_router(runtime=runtime, profile=profile))
    install_local_auth(app, login=login, profile=profile)
    allowed = LOCAL_AUTH_PATHS | DIAGNOSTIC_PATHS | {REGISTER_PATH, IDENTITY_PATH, ACCEPT_PATH, ACCEPT_READINESS, COMPANY_USERS_PATH, ACCESS_PATH, DASHBOARD_PATH, '/api/v1/auth/me', '/api/v1/auth/logout', '/api/v1/auth/readiness'}

    if platform_admin:
        from app.platform_activation import qualify
        from app.services.platform_login import PlatformPasswordLogin
        from app.api.routes.platform_admin import create_platform_router
        def platform_guard(candidate):
            profile.check(candidate)
            with candidate.engine.connect() as c:
                with c.begin():
                    c.exec_driver_sql('SET TRANSACTION READ ONLY')
                    qualify(c)
        platform_profile=BrowserAuthProfile(profile.origin,platform_guard)
        platform_profile.check(sql)
        platform_login=PlatformPasswordLogin(runtime=runtime,qualification_guard=platform_guard,enabled=True)
        app.include_router(create_platform_router(runtime=runtime,profile=platform_profile,login=platform_login))

    from app.api.routes.maintenance_execution import create_maintenance_execution_router
    app.include_router(create_maintenance_execution_router(runtime=runtime,profile=profile))
    from app.api.routes.maintenance_effectiveness import create_maintenance_effectiveness_router
    app.include_router(create_maintenance_effectiveness_router(runtime=runtime, profile=profile))

    from app.api.routes.alerts import create_alerts_router
    app.include_router(create_alerts_router(runtime=runtime, profile=profile))

    from app.api.routes.analytics import create_analytics_router
    app.include_router(create_analytics_router(runtime=runtime, profile=profile))

    if ingestion:
        from app.ingestion_activation import qualify as qualify_ingestion
        from app.services.ingestion import IngestionService
        from app.api.routes.ingestion import create_ingestion_router
        with sql.engine.connect() as connection:
            qualify_ingestion(connection)
        def ingestion_guard(candidate):
            profile.check(candidate)
            with candidate.engine.connect() as connection:
                qualify_ingestion(connection)
        service = IngestionService(sql=sql, guard=ingestion_guard)
        app.state.ingestion_service = service
        app.include_router(create_ingestion_router(service=service, profile=profile))

    if ingestion_management:
        from app.ingestion_activation import qualify_management
        from app.services.ingestion_management import IngestionManagementService
        from app.api.routes.ingestion_management import create_ingestion_management_router
        with sql.engine.connect() as connection:
            qualify_management(connection)
        def management_guard(candidate):
            profile.check(candidate)
            with candidate.engine.connect() as connection:
                qualify_management(connection)
        management = IngestionManagementService(runtime, management_guard)
        app.state.ingestion_management_service = management
        app.include_router(create_ingestion_management_router(runtime=runtime,profile=profile,service=management))

    if sensors_write:
        from app.sensor_write_activation import qualify as qualify_sensor_writes
        from app.services.sensor_write import SensorWriteService
        from app.api.routes.sensor_write import create_sensor_write_router
        def sensor_guard(candidate):
            profile.check(candidate)
            with candidate.engine.connect() as connection:
                connection.exec_driver_sql('SET TRANSACTION READ ONLY')
                qualify_sensor_writes(connection)
        sensor_guard(sql)
        sensor_service = SensorWriteService(runtime, sensor_guard)
        app.state.sensor_write_service = sensor_service
        app.include_router(create_sensor_write_router(runtime=runtime, profile=profile, service=sensor_service))

    # Specific AUTH/ADMIN routes must precede the generic resource/id matcher.
    app.include_router(create_professional_business_router(runtime=runtime, profile=profile))

    @app.middleware('http')
    async def local_surface(request, call_next):
        if (request.url.scheme + '://' + request.url.netloc != profile.origin
                or getattr(app.state, 'b2b_auth_runtime', None) is not runtime
                or getattr(app.state, 'sql_runtime', None) is not sql
                or getattr(app.state, 'local_auth_runtime', None) is not runtime
                or getattr(app.state, 'b2b_runtime', None) is not None):
            return JSONResponse({'detail': 'LOCAL_RUNTIME_UNAVAILABLE'}, status_code=503, headers=HEADERS)
        path = request.url.path
        platform_path = platform_admin and path.startswith('/api/v1/platform/')
        business = BUSINESS_PATH.fullmatch(path) is not None
        user_access_read = request.method == 'GET' and USER_ACCESS_PATH.fullmatch(path) is not None
        permission_admin = (permissions_management and request.method in ('GET', 'PATCH')
            and re.fullmatch(r'/api/v1/professional/users/[1-9][0-9]*/permissions', path) is not None)
        prediction_read = request.method == 'GET' and re.fullmatch(r'/api/v1/equipments/[1-9][0-9]*/predictions', path) is not None
        p101_analysis = request.method == 'POST' and re.fullmatch(r'/api/v1/equipments/[1-9][0-9]*/p101-analysis', path) is not None
        r102_history = (request.method == 'GET' and re.fullmatch(r'/api/v1/equipments/[1-9][0-9]*/r102-recommendations(?:/[1-9][0-9]*(?:/(?:tracking|maintenance))?)?', path) is not None
            or request.method == 'POST' and re.fullmatch(r'/api/v1/equipments/[1-9][0-9]*/r102-recommendations(?:/[1-9][0-9]*/(?:tracking|maintenance))?', path) is not None)
        maintenance_execution = (request.method in ('GET','POST') and re.fullmatch(r'/api/v1/maintenance/[1-9][0-9]*/execution',path) is not None
            or request.method=='GET' and re.fullmatch(r'/api/v1/maintenance/[1-9][0-9]*/execution-assignees',path) is not None)
        maintenance_effectiveness = (request.method in ('GET', 'POST') and re.fullmatch(r'/api/v1/maintenance/[1-9][0-9]*/effectiveness', path) is not None
            or request.method == 'GET' and re.fullmatch(r'/api/v1/maintenance/[1-9][0-9]*/effectiveness/[1-9][0-9]*', path) is not None)
        company_update = (request.method == 'PATCH'
                          and re.fullmatch(r'/api/v1/companies/[1-9][0-9]*', path) is not None)
        alert_path = (request.method == 'GET' and re.fullmatch(r'/api/v1/alerts(?:/(?:indicators|[1-9][0-9]*))?', path) is not None
            or request.method == 'POST' and re.fullmatch(r'/api/v1/alerts/[1-9][0-9]*/acknowledgement', path) is not None)
        from app.api.routes.sensor_write import CAPABILITIES, write_path
        sensor_command = sensors_write and write_path(request.method, path)
        sensor_capabilities = sensors_write and request.method == 'GET' and path == CAPABILITIES
        if business and request.method != 'GET' and not company_update and not sensor_command:
            return JSONResponse({'detail': 'READ_ONLY_WORKSPACE'}, status_code=403, headers=HEADERS)
        analytics_path = request.method == 'GET' and path == '/api/v1/analytics'
        ingestion_path = ingestion and (request.method == 'POST' and path == '/api/v1/ingestion/batches'
            or request.method == 'GET' and re.fullmatch(r'/api/v1/ingestion/batches/[0-9a-f-]{36}', path) is not None)
        ingestion_path = ingestion_path or ingestion_management and (request.method=='GET' and re.fullmatch(r'/api/v1/ingestion-management/(?:catalogue|sources(?:/[0-9a-f-]{36})?|batches(?:/[0-9a-f-]{36})?|refusals(?:/[0-9a-f-]{36})?|measurements/[1-9][0-9]*/provenance)',path) is not None
            or request.method=='POST' and re.fullmatch(r'/api/v1/ingestion-management/(?:sources(?:/[0-9a-f-]{36}/(?:rotate|revoke))?|csv/(?:preview|confirm))',path) is not None)
        if not sensor_capabilities and not ingestion_path and not analytics_path and not alert_path and not platform_path and not business and not user_access_read and not permission_admin and not prediction_read and not p101_analysis and not r102_history and not maintenance_execution and not maintenance_effectiveness and INVITATION_PATH.fullmatch(path) is None and path.startswith(('/api', '/auth', '/__dev', '/docs', '/redoc', '/openapi')) and path not in allowed:
            return JSONResponse({'detail': 'NOT_FOUND'}, status_code=404, headers=HEADERS)
        response = await call_next(request)
        response.headers.update(HEADERS)
        if not path.startswith(('/api', '/auth', '/__dev', '/docs', '/redoc', '/openapi')):
            # The existing API CSP intentionally denies scripts. Angular needs
            # its own self-hosted assets and dynamically inserted theme styles.
            response.headers['Content-Security-Policy'] = (
                "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; font-src 'self' data:; connect-src 'self'; "
                "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
        return response

    @app.get('/connexion', include_in_schema=False)
    @app.get('/mes-acces', include_in_schema=False)
    @app.get('/utilisateurs', include_in_schema=False)
    @app.get('/invitation', include_in_schema=False)
    @app.get('/entreprises/{company_id}/dashboard', include_in_schema=False)
    @app.get('/', include_in_schema=False)
    def angular_page():
        return FileResponse(build / 'index.html')

    for prefix in ('dashboard', 'companies', 'sites', 'equipments', 'sensors', 'measurements', 'data-acquisition', 'maintenance', 'predictions', 'equipment-monitoring', 'alerts', 'analytics', 'predictive-insights', 'administration'):
        app.add_api_route('/' + prefix, angular_page, methods=['GET'], include_in_schema=False)
        app.add_api_route('/' + prefix + '/{rest:path}', angular_page, methods=['GET'], include_in_schema=False)

    app.mount('/', StaticFiles(directory=build, follow_symlink=False))
    return runtime
