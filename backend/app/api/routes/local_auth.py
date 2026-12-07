"""Opt-in same-origin local login; existing /me and /logout remain authoritative."""
import json

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.api.routes.b2b_login import HEADERS
from app.api.routes.local_auth_paths import LOCAL_AUTH_PATHS
from app.application_session_store import SessionStoreRejected
from app.core.b2b_browser import BROWSER_BRIDGE, BrowserAuthProfile
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.local_auth import LocalPasswordLogin, LoginLimited


def install_local_auth(app, *, login, profile):
    """Explicit pre-serve binding after professional runtime installation.

    The supplied guard must qualify credential schema/ACLs on the SAME runtime.
    No DDL, engine creation or provisioning takes place here.
    """
    if (type(login) is not LocalPasswordLogin or type(profile) is not BrowserAuthProfile
            or getattr(app.state, 'b2b_auth_runtime', None) is not login.runtime
            or getattr(app.state, 'sql_runtime', None) is not login.runtime.sql
            or getattr(app.state, 'b2b_runtime', None) is not None
            or getattr(app.state, 'local_auth_runtime', None) is not None):
        raise ValueError('EXPLICIT_LOCAL_AUTH_RUNTIME_REQUIRED')
    profile.check(login.runtime.sql)
    login.check()
    login.runtime.identity_display_enabled = True
    router = APIRouter()

    def qualified(request):
        if (getattr(request.app.state, 'local_auth_runtime', None) is not login.runtime
                or getattr(request.app.state, 'b2b_auth_runtime', None) is not login.runtime
                or getattr(request.app.state, 'sql_runtime', None) is not login.runtime.sql
                or getattr(request.app.state, 'b2b_runtime', None) is not None):
            raise CallerForbidden()
        if (request.url.scheme + '://' + request.url.netloc != profile.origin
                or request.query_params or request.headers.getlist('authorization')
                or request.headers.getlist('origin') not in ([], [profile.origin])
                or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                or (request.method == 'POST' and request.headers.getlist('origin') != [profile.origin])):
            raise CallerForbidden()
        profile.check(login.runtime.sql)
        login.check()

    def failure(status):
        return JSONResponse({'detail': 'LOCAL_LOGIN_LIMITED' if status == 429 else 'LOCAL_LOGIN_UNAVAILABLE'
            if status == 503 else 'LOCAL_LOGIN_DENIED'}, status_code=status,
            headers={**HEADERS, **({'Retry-After': '900'} if status == 429 else {})})

    @router.get('/api/v1/auth/local/readiness')
    def readiness(request: Request):
        try:
            qualified(request)
            return JSONResponse({'status': 'ready', 'profile': 'local-auth', 'bridgeVersion': BROWSER_BRIDGE}, headers=HEADERS)
        except CallerForbidden:
            return failure(403)
        except Exception:
            return failure(503)

    @router.post('/api/v1/auth/local/login')
    async def authenticate(request: Request):
        try:
            await run_in_threadpool(qualified, request)
            if request.headers.get('content-type', '').split(';')[0].strip().lower() != 'application/json':
                return failure(401)
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 4096:
                    return failure(401)
            # Avoid FastAPI/Pydantic validation errors reflecting passwords.
            def no_duplicate_keys(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError()
                    result[key] = value
                return result
            data = json.loads(body, object_pairs_hook=no_duplicate_keys)
            body.clear()
            if (type(data) is not dict or set(data) != {'email', 'password'}
                    or type(data['email']) is not str or type(data['password']) is not str):
                return failure(401)
            if request.client is None:
                return failure(403)
            issued = await run_in_threadpool(login.login, email=data['email'], password=data['password'], peer=request.client.host)
            data.clear()
            return JSONResponse({'token_type': 'Bearer', 'session_token': issued.secret,
                'absolute_expires_at': issued.record.absolute_expires_at.isoformat()}, headers=HEADERS)
        except LoginLimited:
            return failure(429)
        except CallerForbidden:
            return failure(403)
        except CallerProviderUnavailable:
            return failure(503)
        except (SessionStoreRejected, ValueError, UnicodeError):
            return failure(401)
        except Exception:
            return failure(503)

    app.state.local_auth_runtime = login.runtime
    app.include_router(router)
