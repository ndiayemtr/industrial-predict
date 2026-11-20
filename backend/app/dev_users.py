"""Opt-in, memory-only UI demonstration. No OIDC, SQL or professional sessions."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import secrets
from threading import Lock
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

from app.core.authorization import (AccountState, AuthorizationEffect, CompanyMembership,
    MembershipState, Permission, Role, VerifiedIdentity, decide_authorization)

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'infra/development/demo-data.json'
BUILD = ROOT / 'frontend/dist/industrial-predict-ui-dev-users/browser'
ORIGIN = 'http://127.0.0.1:4450'
PREFIX = '/api/dev-users'
TTL = 1800
TOKEN = re.compile(r'dev-users-v1\.[A-Za-z0-9_-]{43}\Z')
HEADERS = {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'no-referrer', 'X-Frame-Options': 'DENY'}
PERMISSIONS = frozenset((Permission.COMPANIES_READ, Permission.ASSETS_READ, Permission.MEASUREMENTS_READ))


class Selection(BaseModel):
    model_config = ConfigDict(extra='forbid')
    user: str


def demo_data():
    """Only the repository fixture is a data source; IDs are local to this process."""
    raw = json.loads(FIXTURE.read_text(encoding='utf-8'))
    if raw['version'] != 'industrial-predict-demo-v1' or [c['code'] for c in raw['companies']] != ['UI47-COMP-A', 'UI47-COMP-B']:
        raise ValueError('DEV_USERS_FIXTURE_REQUIRED')
    snapshots = {}
    for company_id, company in enumerate(raw['companies'], 1):
        sites = [s for s in raw['sites'] if s['company_code'] == company['code']]
        site_codes = {s['code'] for s in sites}
        equipments = [e for e in raw['equipments'] if e['site_code'] in site_codes]
        equipment_codes = {e['code'] for e in equipments}
        sensors = [s for s in raw['sensors'] if s['equipment_code'] in equipment_codes]
        sensor_codes = {s['code'] for s in sensors}
        measurements = [m for m in raw['measurements'] if m['sensor_code'] in sensor_codes]
        snapshots[company_id] = dict(company=dict(id=company_id, **company), sites=sites,
            equipments=equipments, sensors=sensors, measurements=measurements,
            kpis=dict(sites=len(sites), equipments=len(equipments), sensors=len(sensors),
                activeSensors=sum(s['status'] == 'active' for s in sensors), measurements=len(measurements)),
            qualities=dict(Counter(m['quality'] for m in measurements)))
    return snapshots


def create_app(*, demo=False, clock=time.monotonic, static_root=None):
    if demo is not True:
        raise ValueError('EXPLICIT_DEV_USERS_MODE_REQUIRED')
    snapshots = demo_data()
    users = {'A': dict(user='A', label='Utilisateur A', company=snapshots[1]['company']),
             'B': dict(user='B', label='Utilisateur B', company=snapshots[2]['company'])}
    sessions = {}
    lock = Lock()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware('http')
    async def local_only(request, call_next):
        # Fixed Host + Origin protect the local chooser against browser rebinding
        # and cross-origin requests. No forwarded-header trust or CORS surface.
        origins = request.headers.getlist('origin')
        sites = request.headers.getlist('sec-fetch-site')
        if (request.client is None or request.client.host != '127.0.0.1'
                or request.headers.getlist('host') != ['127.0.0.1:4450']
                or request.url.scheme != 'http'
                or any(key == 'forwarded' or key.startswith('x-forwarded-') for key in request.headers)
                or origins not in ([], [ORIGIN]) or sites not in ([], ['same-origin'], ['none'])
                or (request.method == 'POST' and (origins != [ORIGIN] or sites == ['none']))):
            return JSONResponse({'detail': 'LOCAL_DEMO_ONLY'}, status_code=403, headers=HEADERS)
        if ((request.url.path.startswith('/api') and not request.url.path.startswith(PREFIX + '/'))
                or request.url.path.startswith(('/auth', '/__dev', '/docs', '/openapi', '/redoc'))):
            return JSONResponse({'detail': 'NOT_FOUND'}, status_code=404, headers=HEADERS)
        response = await call_next(request)
        response.headers.update(HEADERS)
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'none'"
        return response

    def session(request):
        values = request.headers.getlist('authorization')
        if len(values) != 1 or not values[0].startswith('Bearer '):
            raise HTTPException(401, 'DEV_SESSION_REQUIRED')
        token = values[0][7:]
        if not TOKEN.fullmatch(token):
            raise HTTPException(401, 'DEV_SESSION_REQUIRED')
        digest = hashlib.sha256(token.encode()).digest()
        with lock:
            value = sessions.get(digest)
            if value is None or clock() >= value[1]:
                sessions.pop(digest, None)
                raise HTTPException(401, 'DEV_SESSION_EXPIRED_OR_UNKNOWN')
        return digest, value[0]

    @app.get(PREFIX + '/users')
    def choices():
        return {'mode': 'dev-users', 'identityVerified': False, 'users': list(users.values()), 'ttlSeconds': TTL}

    @app.post(PREFIX + '/session')
    def select_user(selection: Selection):
        if selection.user not in users:
            raise HTTPException(403, 'UNKNOWN_DEV_USER')
        token = 'dev-users-v1.' + secrets.token_urlsafe(32)
        with lock:
            now = clock()
            for expired in [key for key, value in sessions.items() if value[1] <= now]:
                del sessions[expired]
            if len(sessions) >= 128:
                raise HTTPException(429, 'DEV_SESSION_LIMIT')
            sessions[hashlib.sha256(token.encode()).digest()] = (selection.user, now + TTL)
        return dict(mode='dev-users', identityVerified=False, token=token, expiresIn=TTL, profile=users[selection.user])

    def authorized_snapshot(company_id: int, request: Request):
        _, key = session(request)
        company = users[key]['company']['id']
        # A synthetic policy input, NOT evidence of a verified external identity.
        # This namespace and token never enter admit_caller or the B2B stores.
        identity = VerifiedIdentity(company, 'urn:industrial-predict:dev-users', key, AccountState.ACTIVE)
        membership = CompanyMembership(company, company, MembershipState.ACTIVE, Role.READER, PERMISSIONS)
        if any(decide_authorization(identity=identity, memberships=(membership,), company_id=company_id,
            permission=p).effect is not AuthorizationEffect.ALLOW for p in PERMISSIONS):
            raise HTTPException(403, 'DEV_COMPANY_FORBIDDEN')
        return snapshots[company]

    @app.get(PREFIX + '/companies/{company_id}/dashboard')
    def dashboard(company_id: int, request: Request):
        return authorized_snapshot(company_id, request)

    @app.get(PREFIX + '/companies/{company_id}/equipments')
    def equipments(company_id: int, request: Request):
        snapshot = authorized_snapshot(company_id, request)
        # Resolve the complete company through its sites, only after authorization.
        sites = {site['code']: dict(id=index, **site) for index, site in enumerate(snapshot['sites'], 1)}
        timestamps = json.loads(FIXTURE.read_text(encoding='utf-8'))['timestamps']
        items = [dict(**equipment, id=index, site_id=sites[equipment['site_code']]['id'],
                      site_name=sites[equipment['site_code']]['name'],
                      created_at=timestamps['administrative_created_at'],
                      updated_at=timestamps['administrative_updated_at'])
                 for index, equipment in enumerate(snapshot['equipments'], 1) if equipment['site_code'] in sites]
        return dict(company=snapshot['company'], items=items)

    @app.post(PREFIX + '/logout', status_code=204)
    def logout(request: Request):
        digest, _ = session(request)
        with lock:
            sessions.pop(digest, None)
        return Response(status_code=204)

    if static_root is not None:
        static_root = Path(static_root)
        marker = json.loads((static_root / 'dev-users-profile.json').read_text(encoding='utf-8'))
        if marker != {'profile': 'dev-users', 'origin': ORIGIN} or not (static_root / 'index.html').is_file():
            raise ValueError('DEV_USERS_BUILD_REQUIRED')

        @app.get('/demo/equipments')
        @app.get('/demo')
        @app.get('/')
        def page():
            return FileResponse(static_root / 'index.html')

        app.mount('/', StaticFiles(directory=static_root))
    return app


def main():
    parser = argparse.ArgumentParser(description='Local fictional users only; no verified identities')
    parser.add_argument('--demo-users', action='store_true', required=True)
    parser.parse_args()
    import uvicorn
    uvicorn.run(create_app(demo=True, static_root=BUILD), host='127.0.0.1', port=4450,
        proxy_headers=False, access_log=False, log_level='critical', workers=1, reload=False)


if __name__ == '__main__':
    main()
