"""Company collaborators: existing membership permission, read only, no credentials."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select, func

from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.b2b_runtime import B2BRouteRuntime
from app.core.authorization import Permission
from app.core.b2b_browser import BrowserAuthProfile
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.models.professional_account import MembershipRecord, LocalUserRecord

from app.services.user_identity import member_labels

COMPANY_USERS_PATH = '/api/v1/professional/users'


def read_company_users(db, company_id, page=1, page_size=20):
    statement = select(LocalUserRecord.id.label('userId'), MembershipRecord.role,
        LocalUserRecord.state.label('accountState'), MembershipRecord.state.label('membershipState')) \
        .join(MembershipRecord, MembershipRecord.user_id == LocalUserRecord.id) \
        .where(MembershipRecord.company_id == company_id)
    total = db.execute(select(func.count()).select_from(statement.subquery())).scalar_one()
    rows = db.execute(statement.order_by(LocalUserRecord.id).offset((page - 1) * page_size)
                      .limit(page_size)).mappings().all()
    labels = member_labels(db, company_id, {r['userId'] for r in rows}, active_only=False)
    return {'companyId': company_id, 'items': [dict(row) | ({'displayName':labels[row['userId']]} if row['userId'] in labels else {}) for row in rows], 'total': total,
            'page': page, 'page_size': page_size, 'pages': (total + page_size - 1) // page_size}


def create_company_users_router(*, runtime, profile):
    if type(runtime) is not B2BRouteRuntime or type(profile) is not BrowserAuthProfile:
        raise ValueError('PROFESSIONAL_USERS_RUNTIME_REQUIRED')
    router = APIRouter()

    @router.get(COMPANY_USERS_PATH)
    def company_users(request: Request):
        try:
            reference = session_reference_from_request(request)
            if (request.url.scheme + '://' + request.url.netloc != profile.origin
                    or request.headers.getlist('origin') not in ([], [profile.origin])
                    or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])
                    or len(request.headers.getlist('x-company-id')) != 1
                    or set(request.query_params) - {'page', 'page_size'}
                    or any(len(request.query_params.getlist(k)) != 1 for k in request.query_params)):
                raise CallerForbidden()
            if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                    or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                    or getattr(request.app.state, 'b2b_runtime', None) is not None):
                raise CallerProviderUnavailable()
            company = positive(request.headers['x-company-id'])
            page = positive(request.query_params.get('page', '1'))
            size = positive(request.query_params.get('page_size', '20'))
            if size > 100: raise HTTPException(422, 'Page size exceeds 100')
            profile.check(runtime.sql)
            with runtime.authorized_company_read(reference=reference, company_id=company,
                    permissions=(Permission.MEMBERSHIPS_MANAGE,)) as db:
                value = read_company_users(db, company, page, size)
            return JSONResponse(value, headers=HEADERS)
        except Exception as error:
            public = error if isinstance(error, HTTPException) else security_error(error)
            return JSONResponse({'detail': public.detail}, status_code=public.status_code,
                                headers={**HEADERS, **(public.headers or {})})

    return router
