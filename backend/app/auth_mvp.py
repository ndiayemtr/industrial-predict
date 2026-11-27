"""Explicit local MVP policy over existing professional tables and session store."""
from uuid import uuid4

from sqlalchemy import inspect, select, text, UniqueConstraint

from app.models.professional_account import LocalUserRecord, ExternalIdentityRecord, MembershipRecord, MembershipPermissionRecord
from app.models.application_session import ApplicationSessionRecord
from app.models.local_credential import LocalCredentialRecord, LocalLoginBucket
from app.models.company import Company
from app.local_auth import LOCAL_ISSUER, normalize_email
from app.core.authorization import Permission

BASE_REVISION = 'b2b_0002_analyze'
REVISION = 'mvp_0001_local_auth'
TABLES = (LocalUserRecord.__table__, ExternalIdentityRecord.__table__, MembershipRecord.__table__,
          MembershipPermissionRecord.__table__, ApplicationSessionRecord.__table__,
          LocalCredentialRecord.__table__, LocalLoginBucket.__table__)
RIGHTS = {
    'local_users': {'SELECT': ('id', 'state'), 'UPDATE': ('id',)},
    'external_identities': {'SELECT': ('id', 'user_id', 'issuer', 'subject'), 'UPDATE': ('id',)},
    'company_memberships': {'SELECT': ('id', 'user_id', 'company_id', 'state', 'role'), 'UPDATE': ('id',)},
    'membership_permissions': {'SELECT': ('membership_id', 'permission', 'role'), 'UPDATE': ('membership_id',)},
    'application_sessions': {'SELECT': tuple(ApplicationSessionRecord.__table__.columns.keys()),
                             'INSERT': tuple(ApplicationSessionRecord.__table__.columns.keys()),
                             'UPDATE': ('last_activity_at', 'revoked_at', 'replaced_by')},
    'local_credentials': {'SELECT': ('user_id', 'credential_id', 'external_identity_id', 'email', 'password_hash')},
    'local_login_buckets': {'SELECT': ('bucket', 'window_started', 'attempts'),
                           'INSERT': ('bucket', 'window_started', 'attempts'),
                           'UPDATE': ('window_started', 'attempts'), 'DELETE': ()},
}
IDENTIFIERS = {'local_users': 'id', 'external_identities': 'id',
               'company_memberships': 'id', 'membership_permissions': 'membership_id'}
IDENTIFIER_FUNCTION = 'public.auth_mvp_identifier_immutable'
IDENTIFIER_BODY = """
BEGIN
    IF pg_catalog.to_jsonb(NEW)->TG_ARGV[0] IS DISTINCT FROM pg_catalog.to_jsonb(OLD)->TG_ARGV[0] THEN
        RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='MVP_IDENTIFIER_IMMUTABLE';
    END IF;
    RETURN NEW;
END;
"""


def identifier_protection_statements():
    yield f'''CREATE FUNCTION {IDENTIFIER_FUNCTION}() RETURNS pg_catalog.trigger
LANGUAGE plpgsql SECURITY INVOKER
SET search_path TO pg_catalog, pg_temp
AS $mvp_identifier${IDENTIFIER_BODY}$mvp_identifier$'''
    yield f'REVOKE ALL ON FUNCTION {IDENTIFIER_FUNCTION}() FROM PUBLIC'
    for table, column in IDENTIFIERS.items():
        name = 'auth_mvp_immutable_' + table
        yield (f'CREATE TRIGGER {name} BEFORE UPDATE OF {column} ON public.{table} '
               f"FOR EACH ROW EXECUTE FUNCTION {IDENTIFIER_FUNCTION}('{column}')")
        # Ordinary application credentials cannot disable these owner-controlled
        # triggers; ALWAYS also covers session_replication_role=replica.
        yield f'ALTER TABLE public.{table} ENABLE ALWAYS TRIGGER {name}'


def check_identifier_protection(connection):
    row = connection.execute(text('''SELECT p.proowner::regrole::text AS owner,p.prosecdef,
        p.prosrc,p.proconfig,l.lanname,p.prorettype='pg_catalog.trigger'::regtype AS trigger_result
        FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_language l ON l.oid=p.prolang
        WHERE p.oid=to_regprocedure(:function)'''), {'function': IDENTIFIER_FUNCTION + '()'}).mappings().one()
    require(row['owner'] == 'ui47_migrator' and row['prosecdef'] is False
            and row['prosrc'] == IDENTIFIER_BODY and row['lanname'] == 'plpgsql'
            and row['proconfig'] == ['search_path=pg_catalog, pg_temp'] and row['trigger_result'] is True)
    for table, column in IDENTIFIERS.items():
        row = connection.execute(text('''SELECT t.tgenabled,t.tgtype,t.tgisinternal,
            pg_catalog.encode(t.tgargs,'hex') AS args,t.tgattr::text AS attributes,a.attnum
            FROM pg_catalog.pg_trigger t JOIN pg_catalog.pg_attribute a
              ON a.attrelid=t.tgrelid AND a.attname=:column
            WHERE t.tgrelid=to_regclass(:table) AND t.tgname=:trigger
              AND t.tgfoid=to_regprocedure(:function) AND t.tgqual IS NULL'''),
            {'table': 'public.' + table, 'column': column, 'trigger': 'auth_mvp_immutable_' + table,
             'function': IDENTIFIER_FUNCTION + '()'}).mappings().one()
        require(row['tgenabled'] == 'A' and row['tgtype'] == 19 and row['tgisinternal'] is False
                and row['args'] == (column + '\0').encode().hex()
                and row['attributes'] == str(row['attnum']))


def require(value):
    if not value:
        raise ValueError('MVP_AUTH_PRECONDITION_REJECTED')


def grant_statements():
    # Explicit reviewable column grants. Never change schema/account state on startup.
    for table, rights in RIGHTS.items():
        for privilege, columns in rights.items():
            column_sql = ' (' + ', '.join(columns) + ')' if columns else ''
            # Alembic owns the statement terminator in offline SQL rendering.
            yield f'GRANT {privilege}{column_sql} ON TABLE public.{table} TO ui47_app'


def invitation_contract():
    """Additive, opt-in storage/ACL contract; never changes historical defaults."""
    from app.models.company_invitation import CompanyInvitationRecord
    from app.models.invitation_identity import InvitationIdentityRecord
    extra = (CompanyInvitationRecord.__table__, InvitationIdentityRecord.__table__)
    rights = {name: dict(value) for name, value in RIGHTS.items()}
    rights['company_memberships']['INSERT'] = ('user_id', 'company_id', 'state', 'role')
    rights['local_users']['INSERT'] = ('state',)
    rights['external_identities']['INSERT'] = ('user_id', 'issuer', 'subject')
    rights['local_credentials']['INSERT'] = ('user_id', 'credential_id', 'external_identity_id', 'email', 'password_hash')
    for table in extra:
        rights[table.name] = {'SELECT': tuple(table.columns.keys()), 'INSERT': tuple(table.columns.keys()),
            'UPDATE': ('state', 'accepted_at', 'accepted_by', 'membership_id', 'delivery_state',
                       'delivery_requested_at', 'transport_accepted_at', 'delivery_channel_id', 'email_verified_at')
                      if table.name == 'company_invitations' else ('used_at',)}
    return TABLES + extra, rights


def check_schema(connection, *, include_local=True, invitation_support=False):
    require(type(invitation_support) is bool and (not invitation_support or include_local))
    tables = invitation_contract()[0] if invitation_support else TABLES
    inspector = inspect(connection)
    for table in tables if include_local else tables[:-2]:
        columns = inspector.get_columns(table.name, schema='public')
        require([(c['name'], c['nullable']) for c in columns] == [(c.name, c.nullable) for c in table.columns])
        require([str(c['type'].compile(dialect=connection.dialect)) for c in columns]
                == [str(c.type.compile(dialect=connection.dialect)) for c in table.columns])
        require(inspector.get_pk_constraint(table.name, schema='public')['constrained_columns']
                == [c.name for c in table.primary_key.columns])
        actual = inspector.get_foreign_keys(table.name, schema='public')
        require(len(actual) == len(table.foreign_key_constraints))
        unique = {tuple(row['column_names']) for row in inspector.get_unique_constraints(table.name, schema='public')}
        require(all(tuple(c.name for c in constraint.columns) in unique
                    for constraint in table.constraints if isinstance(constraint, UniqueConstraint)))
        for fk in table.foreign_key_constraints:
            require(any(row['constrained_columns'] == [e.parent.name for e in fk.elements]
                        and row['referred_table'] == list(fk.elements)[0].column.table.name
                        and row.get('referred_schema') in (None, 'public')
                        and row['referred_columns'] == [e.column.name for e in fk.elements]
                        and (row.get('options', {}).get('ondelete') or '').upper() == 'RESTRICT' for row in actual))
        policy = connection.execute(text("""SELECT c.relowner::regrole::text='ui47_migrator'
            AND NOT c.relrowsecurity AND NOT c.relforcerowsecurity FROM pg_catalog.pg_class c
            WHERE c.oid=to_regclass(:name) AND c.relkind='r'"""), {'name': 'public.' + table.name}).scalar_one()
        require(policy is True)
    if include_local:
        check_identifier_protection(connection)


def check_rights(connection, *, invitation_support=False):
    require(type(invitation_support) is bool)
    tables, expected_rights = invitation_contract() if invitation_support else (TABLES, RIGHTS)
    safe = connection.exec_driver_sql("""SELECT EXISTS (SELECT 1 FROM pg_catalog.pg_roles
        WHERE rolname='ui47_app' AND rolcanlogin
          AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls))
        AND NOT EXISTS (SELECT 1 FROM pg_catalog.pg_auth_members WHERE member='ui47_app'::regrole)
        AND NOT has_schema_privilege('ui47_app','public','CREATE')
        AND NOT EXISTS (SELECT 1 FROM pg_catalog.pg_namespace n,
            LATERAL aclexplode(COALESCE(n.nspacl,acldefault('n',n.nspowner))) x
            WHERE n.nspname='public' AND x.grantee=0 AND x.privilege_type='CREATE')""").scalar_one()
    require(safe is True)
    for table, rights in expected_rights.items():
        params = {'role': 'ui47_app', 'name': 'public.' + table}
        rows = list(connection.execute(text("""SELECT privilege,
            has_table_privilege(:role,:name,privilege) AS allowed,
            has_table_privilege(:role,:name,privilege||' WITH GRANT OPTION') AS delegated
            FROM (VALUES ('SELECT'),('INSERT'),('UPDATE'),('DELETE'),('TRUNCATE'),
                         ('REFERENCES'),('TRIGGER'),('MAINTAIN')) p(privilege)"""), params).mappings())
        require(len(rows) == 8)
        for row in rows:
            require(row['allowed'] is (row['privilege'] == 'DELETE' and 'DELETE' in rights)
                    and row['delegated'] is False)
        rows = list(connection.execute(text("""SELECT a.attname,privilege,
            has_column_privilege(:role,:name,a.attname,privilege) AS allowed,
            has_column_privilege(:role,:name,a.attname,privilege||' WITH GRANT OPTION') AS delegated
            FROM pg_catalog.pg_attribute a CROSS JOIN
              (VALUES ('SELECT'),('INSERT'),('UPDATE'),('REFERENCES')) p(privilege)
            WHERE a.attrelid=to_regclass(:name) AND a.attnum>0 AND NOT a.attisdropped"""), params).mappings())
        require(len(rows) == 4 * len(next(t for t in tables if t.name == table).columns))
        for row in rows:
            require(row['allowed'] is (row['attname'] in rights.get(row['privilege'], ()))
                    and row['delegated'] is False)
        unsafe = connection.execute(text("""SELECT count(*) FROM (
            SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_class c,
              LATERAL aclexplode(c.relacl) x WHERE c.oid=to_regclass(:name)
            UNION ALL SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_attribute a,
              LATERAL aclexplode(a.attacl) x WHERE a.attrelid=to_regclass(:name)) q
            WHERE grantee=0 OR (grantee='ui47_app'::regrole
                AND (is_grantable OR grantor<>'ui47_migrator'::regrole))"""), params).scalar_one()
        require(unsafe == 0)


def provision(db, *, email, password_hash, company_id=None, company_name=None, company_code=None,
              role, permissions):
    """Trusted administrative transaction ONLY; caller owns identity check/commit.

    No upsert, adoption or password reset. Subsequent changes must lock the user
    first, then identity/memberships/permissions, and revoke sessions atomically.
    """
    email = normalize_email(email)
    require(role in ('reader', 'technician', 'company_admin') and permissions)
    from argon2 import extract_parameters, Type
    profile = extract_parameters(password_hash)
    require(profile.type is Type.ID and profile.version == 19 and profile.memory_cost == 19456 and profile.time_cost == 2
            and profile.parallelism == 1 and profile.hash_len == 32 and profile.salt_len == 16)
    requested = {Permission(value) for value in permissions}
    require(requested <= {Permission.COMPANIES_READ, Permission.ASSETS_READ, Permission.MEASUREMENTS_READ,
                          Permission.PREDICTIONS_READ, Permission.MEMBERSHIPS_MANAGE}
            and (Permission.MEMBERSHIPS_MANAGE not in requested or role == 'company_admin'))
    require((company_id is not None) != (company_name is not None or company_code is not None))
    require(db.execute(select(LocalCredentialRecord.user_id).where(LocalCredentialRecord.email == email)).scalar_one_or_none() is None)
    if company_id is not None:
        require(type(company_id) is int and company_id > 0)
        company = db.execute(select(Company).where(Company.id == company_id)).scalar_one()
    else:
        require(type(company_name) is str and 0 < len(company_name.strip()) <= 150
                and type(company_code) is str and 0 < len(company_code.strip()) <= 50)
        company = Company(name=company_name.strip(), code=company_code.strip())
        db.add(company)
        db.flush()
    user = LocalUserRecord(state='active')
    db.add(user); db.flush()
    credential_id = uuid4()
    identity = ExternalIdentityRecord(user_id=user.id, issuer=LOCAL_ISSUER, subject=str(credential_id))
    db.add(identity); db.flush()
    db.add(LocalCredentialRecord(user_id=user.id, credential_id=credential_id,
                                external_identity_id=identity.id, email=email, password_hash=password_hash))
    member = MembershipRecord(user_id=user.id, company_id=company.id, state='active', role=role)
    db.add(member); db.flush()
    for permission in sorted(requested, key=lambda p: p.value):
        db.add(MembershipPermissionRecord(membership_id=member.id, role=role, permission=permission.value))
    db.flush()
    return {'user_id': user.id, 'company_id': company.id}
