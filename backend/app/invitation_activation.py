"""Single invitation activation plan/verification. No connection on import.

The existing AUTH-MVP launcher owns confirmation, DEV identity and transaction.
All SQL here is preparatory until that separately approved path is invoked.
"""
import re
from sqlalchemy import inspect, text
from app import auth_mvp

SOURCE_REVISION = 'perm_0001_companies_update'
REVISION = 'inv_0001_company_invitations'
NEW_TABLES = ('company_invitations', 'invitation_identity_proofs')
IDENTITY_TABLES = ('local_users', 'external_identities', 'local_credentials')
SEQUENCE_TABLES = ('company_memberships', 'local_users', 'external_identities')


def grants():
    _, rights = auth_mvp.invitation_contract()
    for table in NEW_TABLES:
        for privilege, columns in rights[table].items():
            yield f"GRANT {privilege} ({', '.join(columns)}) ON TABLE public.{table} TO ui47_app"
    yield 'GRANT INSERT (user_id, company_id, state, role) ON TABLE public.company_memberships TO ui47_app'
    for table in IDENTITY_TABLES:
        yield f"GRANT INSERT ({', '.join(rights[table]['INSERT'])}) ON TABLE public.{table} TO ui47_app"
    sequence_sql = """DO $invitation_sequence$
DECLARE seq regclass; seq_schema text; seq_name text;
BEGIN
 SELECT pg_get_serial_sequence('public.company_memberships','id')::regclass INTO STRICT seq;
 IF seq IS NULL THEN RAISE EXCEPTION 'INVITATION_MEMBERSHIP_SEQUENCE_REQUIRED'; END IF;
 SELECT n.nspname,c.relname INTO STRICT seq_schema,seq_name
 FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
 WHERE c.oid=seq AND c.relkind='S' AND c.relowner='ui47_migrator'::regrole;
 IF seq_schema <> 'public' THEN RAISE EXCEPTION 'INVITATION_SEQUENCE_SCOPE_REQUIRED'; END IF;
 IF EXISTS (SELECT 1 FROM pg_catalog.pg_class c,
 LATERAL aclexplode(COALESCE(c.relacl,acldefault('S',c.relowner))) x
 WHERE c.oid=seq AND (x.grantee=0 OR (x.grantee='ui47_app'::regrole
 AND (x.is_grantable OR x.grantor<>'ui47_migrator'::regrole)))) THEN
 RAISE EXCEPTION 'INVITATION_SEQUENCE_ACL_SEPARATE_REVIEW_REQUIRED'; END IF;
 IF has_sequence_privilege('ui47_app',seq,'SELECT') OR has_sequence_privilege('ui47_app',seq,'UPDATE')
 OR has_sequence_privilege('ui47_app',seq,'USAGE WITH GRANT OPTION') THEN
 RAISE EXCEPTION 'INVITATION_SEQUENCE_ACL_SEPARATE_REVIEW_REQUIRED'; END IF;
 EXECUTE format('GRANT USAGE ON SEQUENCE %I.%I TO ui47_app',seq_schema,seq_name);
END; $invitation_sequence$"""
    for table in SEQUENCE_TABLES:
        yield sequence_sql.replace('public.company_memberships', 'public.' + table)


def before(connection):
    auth_mvp.check_schema(connection)
    auth_mvp.check_rights(connection)
    auth_mvp.require(not set(NEW_TABLES) & set(inspect(connection).get_table_names(schema='public')))
    # Existing company permissions/ACL must still match the separately approved source.
    from app.company_permission_plan import postcondition_sql
    connection.execute(text(postcondition_sql()))


def after(connection):
    auth_mvp.require(connection.execute(text('SELECT version_num FROM public.alembic_version')).scalar_one() == REVISION)
    check_storage_invariants(connection)


def check_storage_invariants(connection):
    """Shared invariants; callers must check their own EXACT composite revision."""
    auth_mvp.check_schema(connection, invitation_support=True)
    auth_mvp.check_rights(connection, invitation_support=True)
    inspector = inspect(connection)
    tables, _ = auth_mvp.invitation_contract()
    from sqlalchemy import CheckConstraint
    for table in tables[-2:]:
        expected = {c.name for c in table.constraints if isinstance(c, CheckConstraint)}
        checks = connection.execute(text("""SELECT conname,convalidated FROM pg_catalog.pg_constraint
            WHERE conrelid=to_regclass(:table) AND contype='c'"""), {'table': 'public.' + table.name}).mappings().all()
        auth_mvp.require({row['conname'] for row in checks} == expected and all(row['convalidated'] for row in checks))
    indexes = inspector.get_indexes('company_invitations', schema='public')
    pending = next((i for i in indexes if i['name'] == 'uq_invitations_pending_recipient'), None)
    auth_mvp.require(pending is not None and pending['unique'] and pending['column_names'] == ['company_id', 'email'])
    predicate = str(pending.get('dialect_options', {}).get('postgresql_where', ''))
    auth_mvp.require(re.sub(r'::(?:text|character varying)|[()\s]', '', predicate) == "state='pending'")
    for sequence_table in SEQUENCE_TABLES:
        sequence = connection.exec_driver_sql(f"SELECT pg_get_serial_sequence('public.{sequence_table}','id')").scalar_one()
        auth_mvp.require(sequence is not None)
        rights = connection.execute(text("""SELECT has_sequence_privilege('ui47_app',:seq,'USAGE')
            AND NOT has_sequence_privilege('ui47_app',:seq,'SELECT')
            AND NOT has_sequence_privilege('ui47_app',:seq,'UPDATE')
            AND NOT has_sequence_privilege('ui47_app',:seq,'USAGE WITH GRANT OPTION')"""), {'seq': sequence}).scalar_one()
        auth_mvp.require(rights is True)
        safe = connection.execute(text("""SELECT c.relowner='ui47_migrator'::regrole AND c.relkind='S'
            AND n.nspname='public' AND NOT EXISTS (SELECT 1 FROM
            aclexplode(COALESCE(c.relacl,acldefault('S',c.relowner))) x
            WHERE x.grantee=0 OR (x.grantee='ui47_app'::regrole
              AND (x.is_grantable OR x.grantor<>'ui47_migrator'::regrole)))
            FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
            WHERE c.oid=to_regclass(:seq)"""), {'seq': sequence}).scalar_one()
        auth_mvp.require(safe is True)
    # Preserve AUTH-PERM's constraint and company boundary without pretending the
    # old Alembic revision is still current. Historical plan bytes stay unchanged.
    from app.company_permission_plan import check_sql, NEW_CHECK, acl_boundary_sql, READ_COLUMNS, UPDATE_COLUMNS
    required = '\n'.join(f"IF NOT has_column_privilege('ui47_app','public.companies','{column}','{privilege}') "
        "THEN RAISE EXCEPTION 'INVITATION_COMPANY_ACL_CHANGED'; END IF;"
        for privilege, columns in (('SELECT', READ_COLUMNS), ('UPDATE', UPDATE_COLUMNS)) for column in columns)
    connection.execute(text(f"DO $inv_company_boundary$ DECLARE actual_check text; check_matches boolean; "
        f"BEGIN {check_sql(NEW_CHECK)} {acl_boundary_sql()} {required} END; $inv_company_boundary$"))
