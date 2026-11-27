"""Invitation HTTP integration, closed unless all server dependencies are bound.

No token in an administration response; no email service or identity issuer.
Request/response body logging must remain disabled for acceptance and delivery.
"""
from dataclasses import dataclass
import json
import re
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.api.b2b import session_reference_from_request, security_error
from app.api.routes.b2b_login import HEADERS
from app.api.routes.professional_business import positive
from app.b2b_runtime import B2BRouteRuntime
from app.company_invitation_store import PostgresInvitationStore
from app.core.authorization import Permission, Role
from app.core.b2b_browser import BrowserAuthProfile
from app.core.caller_session import CallerForbidden, CallerProviderUnavailable
from app.core.company_invitations import InvitationRejected, InvitationService, READER_CANDIDATE, email
from app.application_session_store import SessionStoreRejected
from app.local_auth import LoginLimited
from app.invitation_delivery import valid_receipt

INVITATIONS_PATH = '/api/v1/professional/invitations'
ACCEPT_PATH = '/api/v1/auth/invitations/accept'
ACCEPT_READINESS = '/api/v1/auth/invitations/readiness'
IDENTITY_PATH = '/api/v1/auth/invitations/identity'
REGISTER_PATH = '/api/v1/auth/invitations/register'
INVITATION_PATH = re.compile(r'/api/v1/professional/invitations(?:/readiness|/[0-9a-f-]{36}/revoke)?')


@dataclass(frozen=True, slots=True, repr=False)
class InvitationBinding:
    """Trusted deployment dependencies, never selected from an HTTP request.

    There is NO default binding in AUTH-MVP. identity_guard must qualify a real
    issuer/purpose separation; reference_reader must reject business bearers.
    delivery receives secrets only through a confidential, non-logging channel.
    """
    store: PostgresInvitationStore
    identity_guard: object
    reference_reader: object
    delivery: object
    identity_issuer: object = None
    create_limiter: object = None

    def check(self, runtime):
        from app.restricted_invitation_identity import LocalRestrictedIdentityLoader
        if (type(self.store) is not PostgresInvitationStore or self.store.runtime is not runtime
                or self.store.delegation != READER_CANDIDATE
                or self.store.identity_loader is None
                or not callable(self.create_limiter)
                or not all(callable(x) for x in (self.identity_guard, self.reference_reader, self.delivery))
                or not callable(getattr(self.delivery, 'qualify', None))
                or self.delivery.qualify() is not None
                or self.identity_guard() is not None):
            raise CallerProviderUnavailable()
        if (isinstance(self.store.identity_loader, LocalRestrictedIdentityLoader)
                and self.store.identity_loader.purpose_guard is None):
            raise CallerProviderUnavailable()
        check = getattr(self.store.identity_loader, 'check', None)
        if callable(check):
            check()


def _response(value, status=200):
    return JSONResponse(value, status_code=status, headers=HEADERS)


def _error(error):
    if isinstance(error, SessionStoreRejected):
        return JSONResponse({'detail': 'AUTHENTICATION_REQUIRED'}, status_code=401,
            headers={**HEADERS, 'WWW-Authenticate': 'Invitation'})
    if isinstance(error, LoginLimited):
        return _response({'detail': 'LOCAL_LOGIN_LIMITED'}, 429)
    if isinstance(error, InvitationRejected):
        return _response({'detail': 'INVITATION_REFUSED'}, 403)
    public = error if isinstance(error, HTTPException) else security_error(error)
    return JSONResponse({'detail': public.detail}, status_code=public.status_code,
                        headers={**HEADERS, **(public.headers or {})})


async def _body(request, keys):
    if request.headers.get('content-type', '').split(';')[0].lower().strip() != 'application/json':
        raise HTTPException(422, 'INVITATION_INPUT_INVALID')
    raw = bytearray()
    async for part in request.stream():
        raw.extend(part)
        if len(raw) > 4096:
            raise HTTPException(422, 'INVITATION_INPUT_INVALID')
    def unique(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError()
            value[key] = item
        return value
    try:
        value = json.loads(raw, object_pairs_hook=unique)
        if type(value) is not dict or set(value) != set(keys):
            raise ValueError()
        return value
    except (ValueError, UnicodeError):
        raise HTTPException(422, 'INVITATION_INPUT_INVALID') from None
    finally:
        raw.clear()


def create_company_invitations_router(*, runtime, profile, binding=None):
    if (type(runtime) is not B2BRouteRuntime or type(profile) is not BrowserAuthProfile
            or (binding is not None and type(binding) is not InvitationBinding)):
        raise ValueError('INVITATION_RUNTIME_REQUIRED')
    router = APIRouter()

    def boundary(request, *, write=False):
        if write and request.headers.getlist('origin') != [profile.origin]:
            raise CallerForbidden()
        if (request.url.scheme + '://' + request.url.netloc != profile.origin
                or request.headers.getlist('origin') not in ([], [profile.origin])
                or request.headers.getlist('sec-fetch-site') not in ([], ['same-origin'])):
            raise CallerForbidden()
        if (getattr(request.app.state, 'b2b_auth_runtime', None) is not runtime
                or getattr(request.app.state, 'sql_runtime', None) is not runtime.sql
                or getattr(request.app.state, 'b2b_runtime', None) is not None):
            raise CallerProviderUnavailable()
        profile.check(runtime.sql)

    def manager_context(request, *, write=False):
        reference = session_reference_from_request(request)
        boundary(request, write=write)
        if len(request.headers.getlist('x-company-id')) != 1:
            raise CallerForbidden()
        company = positive(request.headers['x-company-id'])
        with runtime.authorized_company_read(reference=reference, company_id=company,
                permissions=(Permission.MEMBERSHIPS_MANAGE,)):
            pass
        return reference, company

    def enabled():
        if binding is None:
            raise CallerProviderUnavailable()
        binding.check(runtime)
        return InvitationService(binding.store, policy=READER_CANDIDATE)

    @router.get(INVITATIONS_PATH + '/readiness')
    def readiness(request: Request):
        try:
            reference, company = manager_context(request)
            if request.query_params:
                raise CallerForbidden()
            if binding is None:
                return _response({'companyId': company, 'available': False, 'roles': []})
            enabled()
            with binding.store.transaction() as tx:
                tx.manager(reference, company)
                if not tx.company_active(company):
                    raise CallerForbidden()
            return _response({'companyId': company, 'available': True, 'roles': ['reader']})
        except Exception as error:
            return _error(error)

    @router.get(INVITATIONS_PATH)
    def listing(request: Request):
        try:
            reference, company = manager_context(request)
            if set(request.query_params) - {'page'} or len(request.query_params.getlist('page')) > 1:
                raise CallerForbidden()
            page = positive(request.query_params.get('page', '1'))
            items = enabled().list(reference=reference, company_id=company, page=page)
            return _response({'companyId': company, 'items': items, 'page': page, 'hasMore': len(items) == 20})
        except Exception as error:
            return _error(error)

    @router.post(INVITATIONS_PATH)
    async def creating(request: Request):
        try:
            reference, company = await run_in_threadpool(manager_context, request, write=True)
            if request.query_params:
                raise CallerForbidden()
            service = enabled()
            data = await _body(request, {'email', 'role'})
            if data['role'] != 'reader':
                raise CallerForbidden()
            recipient = email(data['email'])
            if request.client is None:
                raise CallerForbidden()
            await run_in_threadpool(binding.create_limiter, reference, company, request.client.host)
            proposal = await run_in_threadpool(service.create, reference=reference, company_id=company,
                                                recipient=recipient, requested_role=Role.READER)
            # The transaction is committed. Delivery failure MUST NOT be reported
            # as a rolled-back creation or as an email successfully sent.
            delivery = 'unavailable'
            current = proposal.invitation
            try:
                current = await run_in_threadpool(binding.store.record_delivery, reference=reference,
                    company_id=company, proposal=proposal, state='requested')
                receipt = await run_in_threadpool(binding.delivery, proposal)
                if not valid_receipt(receipt, proposal):
                    raise CallerProviderUnavailable()
                current = await run_in_threadpool(binding.store.record_delivery, reference=reference,
                    company_id=company, proposal=proposal, state='transport_accepted', receipt=receipt)
                delivery = 'transport_accepted'
            except Exception:
                if current.delivery_state == 'requested':
                    try:
                        current = await run_in_threadpool(binding.store.record_delivery, reference=reference,
                            company_id=company, proposal=proposal, state='failed')
                    except Exception:
                        pass  # Commit may be uncertain; never retry the delivery.
            return _response({'companyId': company, 'invitation': current.public(max(current.created_at, runtime.clock())), 'delivery': delivery}, 201)
        except Exception as error:
            return _error(error)

    @router.post(INVITATIONS_PATH + '/{invitation_id}/revoke')
    def revoking(invitation_id: str, request: Request):
        try:
            reference, company = manager_context(request, write=True)
            if request.query_params or request.headers.get('content-length', '0') != '0':
                raise HTTPException(422, 'INVITATION_INPUT_INVALID')
            try:
                invitation_id = UUID(invitation_id)
            except ValueError:
                raise HTTPException(422, 'INVITATION_INPUT_INVALID') from None
            enabled().revoke(reference=reference, company_id=company, invitation_id=invitation_id)
            return _response({'companyId': company, 'revoked': True})
        except Exception as error:
            return _error(error)

    @router.get(ACCEPT_READINESS)
    def acceptance_readiness(request: Request):
        try:
            boundary(request)
            # No issuer/binding is shipped. A public readiness label is never
            # identity proof; a future deployment must qualify the real issuer.
            if binding is None:
                return _response({'identityAvailable': False, 'registrationAvailable': False})
            enabled()
            return _response({'identityAvailable': binding.identity_issuer is not None,
                'registrationAvailable': callable(getattr(binding.identity_issuer, 'register', None))})
        except Exception as error:
            return _error(error)

    @router.post(ACCEPT_PATH)
    async def accepting(request: Request):
        try:
            await run_in_threadpool(boundary, request, write=True)
            service = enabled()
            if request.query_params:
                raise CallerForbidden()
            # Qualified server parser/issuer only; no business-session fallback.
            reference = await run_in_threadpool(binding.reference_reader, request)
            data = await _body(request, {'invitationId', 'companyId', 'token'})
            if type(data['companyId']) is not int or data['companyId'] <= 0 or type(data['invitationId']) is not str:
                raise HTTPException(422, 'INVITATION_INPUT_INVALID')
            try:
                invitation_id = UUID(data['invitationId'])
            except ValueError:
                raise HTTPException(422, 'INVITATION_INPUT_INVALID') from None
            member = await run_in_threadpool(service.accept, reference=reference, company_id=data['companyId'],
                invitation_id=invitation_id, token=data['token'])
            return _response({'companyId': member.company_id, 'accepted': True})
        except Exception as error:
            return _error(error)

    @router.post(IDENTITY_PATH)
    async def issue_identity(request: Request):
        try:
            await run_in_threadpool(boundary, request, write=True)
            enabled()
            if binding.identity_issuer is None:
                raise CallerProviderUnavailable()
            if request.query_params or request.client is None:
                raise CallerForbidden()
            if request.headers.getlist('authorization'):
                raise CallerForbidden()
            data = await _body(request, {'email', 'password', 'invitationId', 'companyId', 'token'})
            if type(data['companyId']) is not int or data['companyId'] <= 0 or type(data['invitationId']) is not str:
                raise HTTPException(422, 'INVITATION_INPUT_INVALID')
            try:
                invitation_id = UUID(data['invitationId'])
            except ValueError:
                raise HTTPException(422, 'INVITATION_INPUT_INVALID') from None
            issued = await run_in_threadpool(binding.identity_issuer.issue,
                email=data['email'], password=data['password'], peer=request.client.host,
                invitation_id=invitation_id, company_id=data['companyId'], token=data['token'])
            return _response({'proof': issued.secret, 'expiresAt': issued.expires_at.isoformat()})
        except Exception as error:
            return _error(error)

    @router.post(REGISTER_PATH)
    async def register_identity(request: Request):
        try:
            await run_in_threadpool(boundary, request, write=True)
            enabled()
            if binding.identity_issuer is None or request.query_params or request.client is None or request.headers.getlist('authorization'):
                raise CallerForbidden()
            data = await _body(request, {'email', 'password', 'invitationId', 'companyId', 'token'})
            if type(data['companyId']) is not int or data['companyId'] <= 0 or type(data['invitationId']) is not str:
                raise SessionStoreRejected()
            await run_in_threadpool(binding.identity_issuer.register, email=data['email'], password=data['password'],
                peer=request.client.host, invitation_id=UUID(data['invitationId']), company_id=data['companyId'], token=data['token'])
            return _response({'registrationProcessed': True})
        except Exception as error:
            return _error(error)

    @router.delete(IDENTITY_PATH)
    def revoke_identity(request: Request):
        try:
            boundary(request, write=True)
            enabled()
            if request.query_params:
                raise CallerForbidden()
            if binding.identity_issuer is None:
                raise CallerProviderUnavailable()
            binding.identity_issuer.revoke(binding.reference_reader(request))
            return _response({'revoked': True})
        except Exception as error:
            return _error(error)

    return router


def bind_auth_mvp_invitations(runtime, login, *, storage_guard, recipient_assurance, delivery):
    """Future approved server factory only. No default destination/configuration."""
    from app.invitation_identity import AuthMvpInvitationIdentity, restricted_request_reference
    if recipient_assurance is None or delivery is None or not callable(storage_guard):
        raise CallerProviderUnavailable()
    issuer = AuthMvpInvitationIdentity(login, recipient_assurance=recipient_assurance)
    issuer.check()
    store = PostgresInvitationStore(runtime, qualification_guard=storage_guard,
        identity_loader=issuer, delegation=READER_CANDIDATE)
    from app.invitation_delivery import reserve_creation
    return InvitationBinding(store, issuer.check, restricted_request_reference, delivery, issuer,
        lambda reference, company, peer: reserve_creation(runtime, reference, company, peer))


def bind_smtp_invitations(runtime, login, *, storage_guard, smtp_config, expected_origin, enabled=False):
    from app.invitation_smtp import SmtpInvitationDelivery
    from app.invitation_email_assurance import DeliveredCodePossession
    if smtp_config.application_origin != expected_origin:
        raise CallerProviderUnavailable()
    delivery = SmtpInvitationDelivery(smtp_config, enabled=enabled)
    delivery.qualify()  # Static TLS/config approval only, never a probe or send.
    return bind_auth_mvp_invitations(runtime, login, storage_guard=storage_guard,
        recipient_assurance=DeliveredCodePossession(), delivery=delivery)
