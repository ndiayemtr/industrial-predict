"""Real local-auth assembly and ASGI dispatch; isolated SQL/qualification doubles.
No live PostgreSQL, credentials, bootstrap, migration or industrial mutation.
"""
import json
from unittest.mock import Mock,MagicMock
import httpx
import pytest
from fastapi import FastAPI
from app.core.b2b_browser import BrowserAuthProfile
from app.local_auth_runtime import install_local_professional
from b2b_runtime.test_runtime import case,offline,SECRET,NOW

ORIGIN='https://localhost:4443'
P101=dict(company_id=101,site_id=202,sensor_id=404,target_measurement_id=11,cutoff_utc=NOW.isoformat())

@pytest.fixture
def mounted_platform(case,tmp_path,monkeypatch):
    (tmp_path/'index.html').write_text('<html>Isolated real assembly</html>',encoding='utf-8')
    (tmp_path/'local-auth-profile.json').write_text(json.dumps(dict(profile='local-auth',origin=ORIGIN)),encoding='utf-8')
    monkeypatch.setattr('app.local_auth_runtime.create_route_runtime',lambda **kw:case.runtime)
    # Only storage/destination proofs are doubles. All production route factories,
    # middleware, parsers and session admission remain mounted by the real installer.
    monkeypatch.setattr('app.permissions_management_activation.qualify',Mock(return_value=None))
    monkeypatch.setattr('app.platform_activation.qualify',Mock(return_value=None))
    case.sql.engine.connect=MagicMock()
    original_execute=case.db.execute
    def execute(statement,*a,**kw):
        if 'admin01_lock_authority' in str(statement):return Mock()
        return original_execute(statement,*a,**kw)
    case.db.execute=Mock(side_effect=execute)
    case.db.scalar=Mock(return_value=None) # Ordinary session has no platform authority.
    app=FastAPI();app.state.sql_runtime=case.sql
    install_local_professional(app,sql=case.sql,profile=BrowserAuthProfile(ORIGIN,Mock(return_value=None)),build=tmp_path,permissions_management=True,platform_admin=True)
    traces=[]
    async def traced(scope,receive,send):
        await app(scope,receive,send)
        endpoint=scope.get('endpoint');route=scope.get('route')
        traces.append((getattr(endpoint,'__module__',None),getattr(route,'path',None)))
    def request(method,path,*,token=None,body=None):
        headers={'Origin':ORIGIN,'Sec-Fetch-Site':'same-origin'}
        if not path.startswith('/api/v1/platform/'):
            headers['X-Company-ID']='101'
        if token:headers['Authorization']='Bearer '+token
        async def send():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=traced),base_url=ORIGIN) as c:
                return await c.request(method,path,headers=headers,json=body)
        return case.client.loop.run_until_complete(send())
    case.request=request;case.traces=traces
    return case

def test_platform_readiness_is_not_captured_as_a_generic_integer_id(mounted_platform):
    c=mounted_platform;response=c.request('GET','/api/v1/platform/readiness')
    assert response.status_code==200 and response.json()==dict(profile='platform-admin',status='ready')
    assert c.traces[-1]==('app.api.routes.platform_admin','/api/v1/platform/readiness')
    assert response.headers['cache-control']=='no-store'

@pytest.mark.parametrize('method,path,body,expected',[
    ('GET','/api/v1/platform/profile',None,401),
    ('GET','/api/v1/platform/companies',None,401),
    ('GET','/api/v1/platform/companies/101/administrators',None,401),
    ('GET','/api/v1/platform/companies/101/administrators/18/permissions',None,401),
    ('PATCH','/api/v1/platform/companies/101/administrators/18/permissions',dict(add=['maintenance:write'],remove=[],reason='Approved isolated routing test'),401),
    ('POST','/api/v1/platform/auth/login',{},401),
    ('POST','/api/v1/platform/auth/logout',None,401),
])
def test_all_platform_routes_resolve_to_their_own_handlers_and_refuse_unauthorized_requests(mounted_platform,method,path,body,expected):
    c=mounted_platform;response=c.request(method,path,body=body)
    assert response.status_code==expected,response.text
    assert c.traces[-1][0]=='app.api.routes.platform_admin'
    if expected==401 and not path.endswith('/auth/login'):
        assert response.headers['www-authenticate']=='Bearer'
    assert c.state.committed==0

def test_ordinary_session_cannot_become_platform_authority_through_routing(mounted_platform):
    c=mounted_platform;response=c.request('GET','/api/v1/platform/profile',token=SECRET)
    assert response.status_code==403,response.text
    assert c.traces[-1][0]=='app.api.routes.platform_admin'
    assert c.state.committed==0

@pytest.mark.parametrize('method,path,body,expected,module',[
    ('GET','/api/v1/equipments',None,401,'professional_business'),
    ('GET','/api/v1/equipments/303',None,401,'professional_business'),
    ('GET','/api/v1/auth/local/readiness',None,200,'local_auth'),
    ('GET','/api/v1/auth/me',None,401,'b2b_auth'),
    ('GET','/api/v1/professional/users/18/permissions',None,401,'company_user_permissions'),
    ('POST','/api/v1/equipments/303/p101-analysis',P101,401,'p101_analysis'),
    ('GET','/api/v1/equipments/303/predictions',None,401,'professional_predictions'),
])
def test_existing_auth_rbac_p101_and_generic_routes_still_resolve(mounted_platform,method,path,body,expected,module):
    c=mounted_platform;response=c.request(method,path,body=body)
    assert response.status_code==expected,response.text
    assert c.traces[-1][0]=='app.api.routes.'+module
    assert c.state.committed==0

def test_administration_spa_uses_existing_build_fallback(mounted_platform):
    response=mounted_platform.request('GET','/administration/connexion')
    assert response.status_code==200 and 'Isolated real assembly' in response.text

def test_invalid_generic_resource_id_remains_closed_by_the_surface(mounted_platform):
    c=mounted_platform
    assert c.request('GET','/api/v1/equipments/invalid').status_code==404
    assert c.state.committed==0


@pytest.mark.parametrize('method,path,body,status', [
    ('GET','/api/v1/equipments/303/r102-recommendations',None,401),
    ('GET','/api/v1/equipments/303/r102-recommendations/1',None,401),
    ('POST','/api/v1/equipments/303/r102-recommendations',{},422),
    ('GET','/api/v1/equipments/303/r102-recommendations/1/tracking',None,401),
    ('POST','/api/v1/equipments/303/r102-recommendations/1/tracking',{'action':'TAKE_OWNERSHIP','expected_version':0},401),
])
def test_integrated_admin_assembly_also_reaches_r102_handlers(mounted_platform,method,path,body,status):
    c=mounted_platform
    response=c.request(method,path,body=body)
    assert response.status_code==status,response.text
    assert c.traces[-1][0]=='app.api.routes.r102_history'
    assert c.state.committed==0
