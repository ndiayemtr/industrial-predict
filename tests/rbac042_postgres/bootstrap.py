"""Render a synthetic source schema only; no engine, credentials or SQL execution.

This is NOT the historical migration chain. Its output must be reviewed and
hashed in the campaign manifest. Source invariants must pass before installation.
The isolated cluster's roles and empty campaign database must already exist.
"""
from sqlalchemy import MetaData
from sqlalchemy.dialects.postgresql import dialect
from sqlalchemy.schema import CreateIndex, CreateTable
from app import auth_mvp, invitation_activation
from app.models.company import Company
from app.company_permission_plan import NEW_CHECK, READ_COLUMNS, UPDATE_COLUMNS


def render():
    metadata = MetaData()
    tables, rights = auth_mvp.invitation_contract()
    for table in (Company.__table__, *tables):
        table.to_metadata(metadata, schema='public', referred_schema_fn=lambda *args: 'public')
    # Only the explicit AUTH-PERM source CHECK changes; no RBAC042 authority yet.
    for constraint in metadata.tables['public.membership_permissions'].constraints:
        if constraint.name == 'ck_membership_permissions_role_cap':
            from sqlalchemy import text
            constraint.sqltext = text(NEW_CHECK)
    # SQLAlchemy stores constraints in sets. Stabilize DDL across processes so
    # the approved file hash remains meaningful at execution time.
    for table in metadata.tables.values():
        def key(constraint):
            return (type(constraint).__name__, constraint.name or '',
                    tuple(column.name for column in constraint.columns),
                    str(getattr(constraint, 'sqltext', '')),
                    tuple(sorted(fk.target_fullname for fk in getattr(constraint, 'elements', ()))))
        for order, constraint in enumerate(sorted(table.constraints, key=key)):
            constraint._creation_order = order
    sql = ['-- SYNTHETIC RBAC042 SOURCE ONLY; review separately before execution.',
           'REVOKE ALL ON SCHEMA public FROM PUBLIC', 'GRANT USAGE ON SCHEMA public TO ui47_app']
    for table in metadata.sorted_tables:
        sql.append(str(CreateTable(table).compile(dialect=dialect())))
        sql.extend(str(CreateIndex(index).compile(dialect=dialect()))
                   for index in sorted(table.indexes, key=lambda index: index.name))
    sql.extend(auth_mvp.identifier_protection_statements())
    sql += ['REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC',
            'REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC']
    for table, privileges in sorted(rights.items()):
        for privilege, columns in sorted(privileges.items()):
            cols = '(' + ','.join(columns) + ')' if columns else ''
            sql.append(f'GRANT {privilege}{cols} ON public.{table} TO ui47_app')
    # invitation_contract already contains invitation column grants; its helper
    # supplies the reviewed exact sequence privileges as well.
    sql.extend(invitation_activation.grants())
    for privilege, columns in (('SELECT', READ_COLUMNS), ('UPDATE', UPDATE_COLUMNS)):
        sql.append(f"GRANT {privilege}({','.join(columns)}) ON public.companies TO ui47_app")
    sql += ['CREATE TABLE public.alembic_version (version_num varchar(32) PRIMARY KEY)',
            "INSERT INTO public.alembic_version VALUES ('inv_0001_company_invitations')"]
    return ';\n'.join(statement.strip().rstrip(';') for statement in sql) + ';\n'


if __name__ == '__main__':
    print(render(), end='')
