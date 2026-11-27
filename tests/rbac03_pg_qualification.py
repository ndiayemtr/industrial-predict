"""Real PostgreSQL qualification, explicit isolated schema/roles and human approval.

No connection or mutation on import. Production sources and migrations unchanged.
The SQL routing below is TEST ONLY: it does not qualify the DEV Alembic executor.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import secrets
import sys
import traceback
from threading import Barrier
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'backend'),str(ROOT/'infra/development')]

from sqlalchemy import MetaData, create_engine, event, insert, select, text, update
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool
from sqlalchemy.schema import CreateTable, CreateIndex
from sqlalchemy.dialects.postgresql import dialect
import auth_mvp as launcher
from local_auth_backup import confirm_interactive
from app import auth_mvp as policy
from app.models.company import Company
from app.models.company_invitation import CompanyInvitationRecord
from app.models.invitation_identity import InvitationIdentityRecord
from app.models.local_credential import LocalCredentialRecord
from app.models.professional_account import LocalUserRecord, ExternalIdentityRecord, MembershipRecord, MembershipPermissionRecord
from app.core.database_runtime import SqlRuntime
from app.b2b_runtime import create_route_runtime
from app.local_auth import LocalPasswordLogin, LOCAL_ISSUER, hash_password
from app.invitation_identity import AuthMvpInvitationIdentity, restricted_reference
from app.invitation_email_assurance import DeliveredCodePossession
from app.company_invitation_store import PostgresInvitationStore
from app.core.company_invitations import InvitationService, READER_CANDIDATE
from app.core.company_invitations import InvitationRejected
from app.core.caller_session import CallerForbidden, CallerUnauthenticated
from app.application_session_store import SessionStoreRejected
from app.company_invitation_store import InvitationStorageUnavailable
from app.core.authorization import Role
from app.application_session_store import session_reference
from app.invitation_delivery import ConfidentialReceipt

SCHEMA = 'rbac03q_20261124a'
OWNER = 'rbac03q_owner_20261124a'
APP = 'rbac03q_app_20261124a'
CONFIG = r'D:\integration\industrial-predict\development\config.json'
SQL_ERRORS = []
SOURCES = (Company.__table__, *policy.TABLES, CompanyInvitationRecord.__table__, InvitationIdentityRecord.__table__)


def metadata():
    result = MetaData()
    for table in SOURCES:
        table.to_metadata(result,schema=SCHEMA,referred_schema_fn=lambda *args:SCHEMA)
    # to_metadata copies a set of constraints; canonicalize the TEST copies so
    # the reviewed DDL hash is independent of object/set ordering and processes.
    for table in result.tables.values():
        def key(constraint):
            return (type(constraint).__name__,constraint.name or '',
                    tuple(column.name for column in constraint.columns),
                    str(getattr(constraint,'sqltext','')),
                    tuple(sorted(fk.target_fullname for fk in getattr(constraint,'elements',()))))
        for order,constraint in enumerate(sorted(table.constraints,key=key)):
            constraint._creation_order=order
    return result


def route_sql(statement):
    """Only namespace routing; values remain bound parameters. No permission bypass."""
    statement = statement.replace('"public".',SCHEMA+'.').replace('public.',SCHEMA+'.')
    statement = re.sub(r'(?i)(SET LOCAL search_path\s*(?:=|TO)\s*)public\b',r'\g<1>'+SCHEMA,statement)
    if re.search(r'(?i)\bpublic\b|\bb2b_lock\s*\.',statement):
        raise ValueError('QUALIFICATION_UNROUTED_NAMESPACE')
    return statement


def setup_sql():
    md = metadata()
    statements = [f'CREATE ROLE {r} NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS' for r in (OWNER,APP)]
    statements += [f'CREATE SCHEMA {SCHEMA} AUTHORIZATION {OWNER}',f'SET LOCAL ROLE {OWNER}']
    for table in md.sorted_tables:
        statements.append(str(CreateTable(table).compile(dialect=dialect())))
        statements.extend(str(CreateIndex(i).compile(dialect=dialect())) for i in sorted(table.indexes,key=lambda i:i.name))
    statements += [s.replace('public.',SCHEMA+'.') for s in policy.identifier_protection_statements()]
    statements += [f'REVOKE ALL ON ALL TABLES IN SCHEMA {SCHEMA} FROM PUBLIC',f'GRANT USAGE ON SCHEMA {SCHEMA} TO {APP}']
    _, rights = policy.invitation_contract()
    rights = {**rights,'companies':{'SELECT':tuple(Company.__table__.columns.keys()),
        'UPDATE':('name','code','description','updated_at')}}
    for table,privileges in rights.items():
        for privilege,columns in privileges.items():
            cols=' ('+', '.join(columns)+')' if columns else ''
            statements.append(f'GRANT {privilege}{cols} ON TABLE {SCHEMA}.{table} TO {APP}')
    for table in ('local_users','external_identities','company_memberships'):
        statements.append(f'GRANT USAGE ON SEQUENCE {SCHEMA}.{table}_id_seq TO {APP}')
    statements.append('RESET ROLE')
    return statements


def review_sql():
    return 'BEGIN;\n'+';\n'.join(setup_sql())+';\nROLLBACK;\n'


def plan():
    return {'operation':'rbac03-schema-qualification','database':'industrial_predict_dev',
        'cluster':'7697614558579179559','schema':SCHEMA,'roles':[OWNER,APP],
        'tables':[t.name for t in metadata().sorted_tables],
        'ddl_sha256':hashlib.sha256(review_sql().encode()).hexdigest(),
        'executor_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'fixtures':'synthetic only; invitation/identity/session/membership tests inside qualification schema',
        'cleanup':'on success only: guarded DROP SCHEMA '+SCHEMA+' CASCADE; DROP ROLE '+APP+'; DROP ROLE '+OWNER}


def scoped_engine(config, role, *, translate=True):
    assert role in (OWNER,APP)
    engine = create_engine(launcher.manage.db_url(config,'admin'),connect_args=launcher.manage.runtime_connect_args(config),
        poolclass=NullPool,echo=False,hide_parameters=True)
    @event.listens_for(engine,'handle_error')
    def sanitized_error(context):
        SQL_ERRORS.append({'sqlstate':getattr(context.original_exception,'sqlstate',None),
                           'operation':(context.statement or '').split(' ',1)[0]})
    @event.listens_for(engine,'connect')
    def restricted(connection, record):
        connection.autocommit=True
        with connection.cursor() as cur:cur.execute('SET ROLE '+role)
        connection.autocommit=False
    if translate:
        @event.listens_for(engine,'before_cursor_execute',retval=True)
        def routing(conn,cursor,statement,params,context,many):
            return route_sql(statement),params
    return engine.execution_options(schema_translate_map={None:SCHEMA,'public':SCHEMA})


def assert_scope(db):
    row = db.execute(text('SELECT current_database(),current_user,current_schema()')).one()
    assert tuple(row)==('industrial_predict_dev',APP,SCHEMA),'QUALIFICATION_SCOPE_REFUSED'


def assert_no_public_rights(connection):
    for table in (*launcher.manage.TABLES,*launcher.manage.B2B_TABLES,'local_credentials','local_login_buckets','alembic_version'):
        for right in ('SELECT','INSERT','UPDATE','DELETE'):
            assert connection.execute(text('SELECT NOT has_table_privilege(:role,:table,:right)'),
                {'role':APP,'table':'public.'+table,'right':right}).scalar_one()
        for right in ('SELECT','INSERT','UPDATE'):
            assert connection.execute(text('SELECT NOT has_any_column_privilege(:role,:table,:right)'),
                {'role':APP,'table':'public.'+table,'right':right}).scalar_one()
        assert connection.execute(text("SELECT NOT EXISTS (SELECT 1 FROM pg_catalog.pg_attribute a CROSS JOIN LATERAL aclexplode(a.attacl) g WHERE a.attrelid=to_regclass(:table) AND g.grantee=to_regrole(:role))"),{'role':APP,'table':'public.'+table}).scalar_one()
    assert connection.execute(text("SELECT NOT EXISTS(SELECT 1 FROM pg_catalog.pg_auth_members WHERE member=to_regrole(:role))"),{'role':APP}).scalar_one()
    assert connection.execute(text("SELECT NOT EXISTS(SELECT 1 FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname NOT IN ('pg_catalog','information_schema') AND p.prosecdef AND has_function_privilege(:role,p.oid,'EXECUTE'))"),{'role':APP}).scalar_one()


def run_tests(config):
    owner = scoped_engine(config,OWNER)
    app = scoped_engine(config,APP)
    md = metadata(); password=secrets.token_urlsafe(24)
    users={17:'admin',18:'recipient',19:'reader',20:'race',21:'rollback',22:'duplicate',23:'expired',24:'revoked'}
    try:
        with owner.begin() as c:
            c.execute(insert(md.tables[SCHEMA+'.companies']),[{'id':101,'name':'Qualification A','code':'QA'}, {'id':102,'name':'Qualification B','code':'QB'}])
            for uid,name in users.items():
                credential=uuid4()
                c.execute(insert(md.tables[SCHEMA+'.local_users']).values(id=uid,state='active'))
                c.execute(insert(md.tables[SCHEMA+'.external_identities']).values(id=uid,user_id=uid,issuer=LOCAL_ISSUER,subject=str(credential)))
                c.execute(insert(md.tables[SCHEMA+'.local_credentials']).values(user_id=uid,credential_id=credential,external_identity_id=uid,email=name+'@example.invalid',password_hash=hash_password(password)))
            c.execute(insert(md.tables[SCHEMA+'.company_memberships']),[{'id':51,'user_id':17,'company_id':101,'state':'active','role':'company_admin'}, {'id':52,'user_id':19,'company_id':101,'state':'active','role':'reader'}])
            c.execute(insert(md.tables[SCHEMA+'.membership_permissions']),[{'membership_id':51,'role':'company_admin','permission':p} for p in ('memberships:manage','companies:read')]+[{'membership_id':52,'role':'reader','permission':'companies:read'}])
        sql=SqlRuntime(app,sessionmaker(bind=app,autoflush=False,expire_on_commit=False))
        runtime=create_route_runtime(sql=sql,locking='postgresql')
        def guard(candidate):
            assert candidate is sql
            with sql.session() as db:
                runtime._configure(db);assert_scope(db)
        login=LocalPasswordLogin(runtime=runtime,qualification_guard=guard,enabled=True)
        issuer=AuthMvpInvitationIdentity(login,recipient_assurance=DeliveredCodePossession())
        store=PostgresInvitationStore(runtime,qualification_guard=assert_scope,identity_loader=issuer,delegation=READER_CANDIDATE)
        service=InvitationService(store,policy=READER_CANDIDATE)
        reference=session_reference(login.login(email='admin@example.invalid',password=password,peer='127.0.0.1').secret)
        reader=session_reference(login.login(email='reader@example.invalid',password=password,peer='127.0.0.2').secret)
        def refused(fn,allowed=(InvitationRejected,CallerForbidden,CallerUnauthenticated,SessionStoreRejected)):
            try:fn()
            except allowed:return
            raise AssertionError('QUALIFICATION_EXPECTED_REFUSAL')
        def invite(email):
            proposal=service.create(reference=reference,company_id=101,recipient=email,requested_role=Role.READER)
            store.record_delivery(reference=reference,company_id=101,proposal=proposal,state='requested')
            store.record_delivery(reference=reference,company_id=101,proposal=proposal,state='transport_accepted',
                receipt=ConfidentialReceipt(proposal.invitation.id,email,datetime.now(timezone.utc),'qualification-synthetic'))
            return proposal
        def proof(proposal,peer):
            return restricted_reference(issuer.issue(email=proposal.invitation.recipient,password=password,peer=peer,
                invitation_id=proposal.invitation.id,company_id=101,token=proposal.token).secret)
        def count(table,where='true'):
            with owner.connect() as c:return c.exec_driver_sql(f'SELECT count(*) FROM {SCHEMA}.{table} WHERE {where}').scalar_one()
        results=[]
        p=invite('recipient@example.invalid')
        assert count('company_invitations')==1 and count('company_memberships','user_id=18')==0
        results.append('persisted_invitation_without_membership')
        refused(lambda:service.create(reference=reader,company_id=101,recipient='denied@example.invalid',requested_role=Role.READER))
        refused(lambda:service.create(reference=reference,company_id=102,recipient='foreign@example.invalid',requested_role=Role.READER))
        refused(lambda:service.create(reference=reference,company_id=101,recipient='role@example.invalid',requested_role=Role.COMPANY_ADMIN))
        results.append('permission_role_and_company_refusals')
        identity=proof(p,'127.0.0.3')
        service.accept(reference=identity,company_id=101,invitation_id=p.invitation.id,token=p.token)
        refused(lambda:service.accept(reference=identity,company_id=101,invitation_id=p.invitation.id,token=p.token))
        assert count('company_memberships','user_id=18')==1
        results.append('acceptance_once')
        p=invite('race@example.invalid');identity=proof(p,'127.0.0.4');barrier=Barrier(2)
        def accept():
            barrier.wait(timeout=10)
            try:service.accept(reference=identity,company_id=101,invitation_id=p.invitation.id,token=p.token);return True
            except (InvitationRejected,CallerForbidden,CallerUnauthenticated,SessionStoreRejected):return False
        with ThreadPoolExecutor(max_workers=2) as workers:
            futures=[workers.submit(accept) for _ in range(2)]
            wins=[future.result(timeout=30) for future in futures]
        assert sum(wins)==1 and count('company_memberships','user_id=20')==1
        results.append('two_independent_acceptances_one_winner')
        p=invite('duplicate@example.invalid');identity=proof(p,'127.0.0.5')
        with owner.begin() as c:c.execute(insert(md.tables[SCHEMA+'.company_memberships']).values(user_id=22,company_id=101,state='active',role='reader'))
        refused(lambda:service.accept(reference=identity,company_id=101,invitation_id=p.invitation.id,token=p.token))
        assert count('company_memberships','user_id=22')==1
        results.append('duplicate_membership_refused')
        p=invite('rollback@example.invalid');identity=proof(p,'127.0.0.6')
        original=issuer.consume_locked
        injection={'called':False}
        def fail(*args):
            injection['called']=True
            raise ValueError('QUALIFICATION_INJECTED_ROLLBACK')
        issuer.consume_locked=fail
        refused(lambda:service.accept(reference=identity,company_id=101,invitation_id=p.invitation.id,token=p.token),allowed=(InvitationStorageUnavailable,))
        issuer.consume_locked=original
        assert injection['called'] and count('company_memberships','user_id=21')==0
        results.append('rollback_removes_half_membership')
        p=invite('expired@example.invalid')
        with owner.begin() as c:c.execute(text(f"UPDATE {SCHEMA}.company_invitations SET expires_at=transport_accepted_at+interval '1 microsecond' WHERE id=:id"),{'id':p.invitation.id})
        refused(lambda:proof(p,'127.0.0.7'))
        p=invite('revoked@example.invalid');service.revoke(reference=reference,company_id=101,invitation_id=p.invitation.id)
        refused(lambda:proof(p,'127.0.0.8'))
        results.append('expired_and_revoked_refused')
        p=invite('signup@example.invalid')
        issuer.register(email=p.invitation.recipient,password=password,peer='127.0.0.9',
            invitation_id=p.invitation.id,company_id=101,token=p.token)
        with owner.connect() as c:
            uid=c.execute(text(f'SELECT user_id FROM {SCHEMA}.local_credentials WHERE email=:email'),{'email':p.invitation.recipient}).scalar_one()
        assert count('company_memberships',f'user_id={uid}')==0
        refused(lambda:login.login(email=p.invitation.recipient,password=password,peer='127.0.0.9'))
        service.accept(reference=proof(p,'127.0.0.9'),company_id=101,invitation_id=p.invitation.id,token=p.token)
        assert count('company_memberships',f'user_id={uid}')==1
        results.append('invited_signup_without_early_business_access')
        with owner.connect() as c:
            zero=c.exec_driver_sql(f"SELECT count(*) FROM {SCHEMA}.membership_permissions p JOIN {SCHEMA}.company_memberships m ON m.id=p.membership_id WHERE m.user_id NOT IN (17,19)").scalar_one()
            assert zero==0
        results.append('no_implicit_permissions')
        direct=scoped_engine(config,APP,translate=False)
        def denied_sql(c,statement):
            from sqlalchemy.exc import DBAPIError
            try:c.exec_driver_sql(statement)
            except DBAPIError as error:
                assert getattr(error.orig,'sqlstate',None)=='42501'
                return
            raise AssertionError('QUALIFICATION_EXPECTED_SQL_DENIAL')
        try:
            with direct.connect() as c:
                denied_sql(c,'SELECT user_id FROM public.local_credentials LIMIT 0')
            with app.connect() as c:
                denied_sql(c,f'UPDATE {SCHEMA}.local_credentials SET email=email WHERE false')
        finally:direct.dispose()
        results.append('effective_acl_denies_public_and_credential_update')
        return results
    finally:
        app.dispose();owner.dispose()


def execute():
    config=launcher.manage.load_config(CONFIG)
    approved=plan()
    confirm_interactive('QUALIFY-RBAC03-SCHEMA',approved)
    admin=launcher.engine(config,'admin')
    try:
        with admin.begin() as c:
            launcher.identity(c,config,'admin',revision='perm_0001_companies_update')
            assert c.exec_driver_sql('SELECT rolsuper FROM pg_roles WHERE rolname=current_user').scalar_one() is True
            assert c.execute(text('SELECT NOT EXISTS(SELECT 1 FROM pg_namespace WHERE nspname=:name)'),{'name':SCHEMA}).scalar_one()
            assert c.execute(text('SELECT NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname IN (:owner,:app))'),{'owner':OWNER,'app':APP}).scalar_one()
            for statement in setup_sql():c.execute(text(statement))
            assert_no_public_rights(c)
        results=run_tests(config)
        with admin.begin() as c:
            launcher.identity(c,config,'admin',revision='perm_0001_companies_update')
            assert_no_public_rights(c)
            assert c.execute(text("SELECT NOT EXISTS(SELECT 1 FROM pg_constraint k JOIN pg_class r ON r.oid=k.confrelid JOIN pg_namespace n ON n.oid=r.relnamespace WHERE n.nspname=:schema AND k.connamespace<>n.oid)"),{'schema':SCHEMA}).scalar_one()
            c.exec_driver_sql('DROP SCHEMA '+SCHEMA+' CASCADE')
            c.exec_driver_sql('DROP ROLE '+APP);c.exec_driver_sql('DROP ROLE '+OWNER)
        print(json.dumps({'qualified':results,'cleanup':'completed','production_migration_executed':False}))
    finally:admin.dispose()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute',action='store_true');args=parser.parse_args()
    if not args.execute:
        print(review_sql());print(json.dumps(plan(),sort_keys=True))
    else:
        try:execute()
        except Exception as error:
            print('QUALIFICATION_STOPPED; NO_AUTOMATIC_RETRY_OR_CLEANUP',file=sys.stderr)
            frame=traceback.extract_tb(error.__traceback__)[-1]
            print(json.dumps({'error_type':type(error).__name__,'location':Path(frame.filename).name+':'+str(frame.lineno),
                              'sql_error_codes':SQL_ERRORS}),file=sys.stderr)
            raise SystemExit(1) from None
