"""Real SQL scenarios, callable only through the explicitly admitted runner.

No pytest collection and no connection on import. Failure leaves evidence in the
campaign database; never retry a commit or delete a historical resource.
"""
from contextlib import contextmanager
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4
import secrets
from threading import Barrier

from sqlalchemy import insert, text
from app.application_session_store import session_reference
from app.models.company import Company
from app.models.professional_account import LocalUserRecord, ExternalIdentityRecord, MembershipRecord, MembershipPermissionRecord
from app.models.application_session import ApplicationSessionRecord
from app.models.local_credential import LocalCredentialRecord
from app.local_auth import LOCAL_ISSUER, hash_password
from app.services.company_permissions import postgres_permission_writer
from rbac042_postgres.runner import connection, concurrent_pair, require


def seed(owner):
    """Fresh synthetic case; never reuse or modify existing users/companies."""
    with owner.begin():
        now = owner.execute(text('SELECT clock_timestamp()')).scalar_one()
        company = owner.execute(insert(Company.__table__).values(name='RBAC042 synthetic', code=uuid4().hex)
                                .returning(Company.id)).scalar_one()
        users = []
        for role in ('company_admin', 'company_admin', 'reader'):
            uid = owner.execute(insert(LocalUserRecord.__table__).values(state='active').returning(LocalUserRecord.id)).scalar_one()
            credential_id = uuid4()
            password_hash = hash_password(secrets.token_urlsafe(32))
            identity = owner.execute(insert(ExternalIdentityRecord.__table__).values(user_id=uid,
                issuer=LOCAL_ISSUER, subject=str(credential_id)).returning(ExternalIdentityRecord.id)).scalar_one()
            owner.execute(insert(LocalCredentialRecord.__table__).values(user_id=uid, credential_id=credential_id,
                external_identity_id=identity, email=f'{credential_id.hex}@rbac042.synthetic.invalid', password_hash=password_hash))
            member = owner.execute(insert(MembershipRecord.__table__).values(user_id=uid, company_id=company,
                role=role, state='active').returning(MembershipRecord.id)).scalar_one()
            ref = session_reference(secrets.token_urlsafe(32))
            owner.execute(insert(ApplicationSessionRecord.__table__).values(secret_digest=ref.digest,
                csrf_digest=secrets.token_hex(32), user_id=uid, external_identity_id=identity,
                authenticated_at=now, created_at=now, last_activity_at=now,
                absolute_expires_at=now+timedelta(hours=1), idle_timeout_seconds=3600,
                absolute_timeout_seconds=3600, contract_version='b2b-session-v1'))
            users.append(SimpleNamespace(id=uid, member=member, ref=ref, role=role))
        actor, target, reader = users
        for permission in ('memberships:manage', 'permissions:manage', 'companies:read', 'predictions:read', 'predictions:analyze'):
            owner.execute(insert(MembershipPermissionRecord.__table__).values(membership_id=actor.member,
                          role='company_admin', permission=permission))
    return SimpleNamespace(company=company, actor=actor, target=target, reader=reader)


def write(app, case, version, add=(), remove=()):
    return postgres_permission_writer(app, reference=case.actor.ref, company_id=case.company,
        user_id=case.target.id, version=version, add=add, remove=remove,
        reason='Qualification PostgreSQL synthétique', audit_id=uuid4())


def snapshot(owner, case):
    with owner.begin():
        return tuple(tuple(owner.execute(text(sql), {'member': case.target.member, 'user': case.target.id}).all())
            for sql in (
                'SELECT permission FROM public.membership_permissions WHERE membership_id=:member ORDER BY permission',
                'SELECT version FROM public.membership_permission_versions WHERE membership_id=:member',
                'SELECT id FROM public.permission_change_audit WHERE membership_id=:member ORDER BY id',
                'SELECT revoked_at FROM public.application_sessions WHERE user_id=:user ORDER BY secret_digest'))


def denied(app, sql, params=None):
    with app.begin():
        try:
            with app.begin_nested():
                app.execute(text(sql), params or {})
        except Exception as error:
            require(getattr(getattr(error, 'orig', None), 'sqlstate', None) in ('42501', '23514'))
        else:
            raise AssertionError('EXPECTED_DATABASE_DENIAL')


def run(manifest, approval):
    results = []
    with connection(manifest, approval, 'scenarios', 'ui47_migrator') as owner:
        case = seed(owner)
        with connection(manifest, approval, 'scenarios', 'ui47_app') as app:
            with app.begin():
                receipt = write(app, case, 0, add=('predictions:read',))
                require(receipt['next_version'] > 0 and receipt['revoked_sessions'] == 1)
            after = snapshot(owner, case)
            require(after[0] == (('predictions:read',),) and len(after[2]) == 1 and after[3][0][0] is not None)
            version = receipt['next_version']
            with app.begin():
                noop = write(app, case, version, add=('predictions:read',))
                require(noop['audit_event_id'] is None and noop['revoked_sessions'] == 0)
            require(snapshot(owner, case) == after)
            with app.begin():
                receipt = write(app, case, version, remove=('predictions:read',))
                require(receipt['next_version'] > version)
            require(snapshot(owner, case)[0] == ())
            results.append('grant_revoke_noop_atomic_audit_and_revocation')
            for sql in (
                "INSERT INTO public.membership_permissions(membership_id,role,permission) VALUES (:member,'company_admin','companies:read')",
                'DELETE FROM public.membership_permissions WHERE membership_id=:member',
                'DELETE FROM public.permission_change_audit WHERE membership_id=:member',
                'UPDATE public.membership_permission_versions SET version=0 WHERE membership_id=:member'):
                denied(app, sql, {'member': case.target.member})
            results.append('app_acl_denials')
        with owner.begin():
            for permission in ('permissions:manage', 'predictions:analyze', 'unknown'):
                try:
                    with owner.begin_nested():
                        owner.execute(insert(MembershipPermissionRecord.__table__).values(
                            membership_id=case.reader.member, role='reader', permission=permission))
                except Exception as error:
                    require(getattr(getattr(error, 'orig', None), 'sqlstate', None) == '23514')
                else:
                    raise AssertionError('ROLE_CEILING_NOT_ENFORCED')
        results.append('reader_role_ceiling')
        case = seed(owner)
        @contextmanager
        def app_connection():
            with connection(manifest, approval, 'scenarios', 'ui47_app') as app:
                yield app
        transactions_started = Barrier(2, timeout=5)
        def contender():
            with app_connection() as app:
                try:
                    with app.begin():
                        # Both PostgreSQL transactions exist before either write.
                        app.execute(text('SELECT txid_current()'))
                        transactions_started.wait()
                        write(app, case, 0, add=('predictions:read',))
                    return 'committed'
                except Exception as error:
                    primary = getattr(getattr(getattr(error, 'orig', None), 'diag', None), 'message_primary', None)
                    require(primary == 'RBAC042_VERSION_CONFLICT')
                    return 'conflict'
        require(sorted(concurrent_pair(contender, contender)) == ['committed', 'conflict'])
        require(len(snapshot(owner, case)[2]) == 1)
        results.append('same_etag_two_connections')
        for table in ('permission_change_audit', 'application_sessions'):
            case = seed(owner)
            before = snapshot(owner, case)
            # Fault injection is in this disposable database only. The trigger
            # is removed on a known outcome; uncertain cleanup is never retried.
            with owner.begin():
                owner.exec_driver_sql("""CREATE FUNCTION public.rbac042_campaign_fault() RETURNS trigger
                    LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'CAMPAIGN_FAULT'; END $$""")
                owner.exec_driver_sql(f'CREATE TRIGGER rbac042_campaign_fault BEFORE INSERT OR UPDATE ON public.{table} '
                                     'FOR EACH ROW EXECUTE FUNCTION public.rbac042_campaign_fault()')
            rollback_proven = False
            try:
                with app_connection() as app:
                    try:
                        with app.begin():
                            write(app, case, 0, add=('predictions:read',))
                    except Exception as error:
                        primary = getattr(getattr(getattr(error, 'orig', None), 'diag', None), 'message_primary', None)
                        require(primary == 'CAMPAIGN_FAULT')
                    else:
                        raise AssertionError('FAULT_DID_NOT_ABORT')
                require(snapshot(owner, case) == before)
                rollback_proven = True
            finally:
                if rollback_proven:
                    with owner.begin():
                        owner.exec_driver_sql(f'DROP TRIGGER rbac042_campaign_fault ON public.{table}')
                        owner.exec_driver_sql('DROP FUNCTION public.rbac042_campaign_fault()')
            results.append(table + '_failure_rollback')
    return {'passed': results, 'not_qualified': [
        'actor_logout_or_authority_loss_during_wait', 'target_login_against_revocation',
        'all_role_ceiling_combinations', 'real_transport_commit_ack_loss'],
        'scenario_campaign_passed': False}
