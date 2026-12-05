"""Platform authority without changing tenant roles, RBAC writer or main revision."""
from alembic import op
from pathlib import Path
revision='admin_0001'
down_revision=None
branch_labels=('platform_admin',)
depends_on=None

def upgrade():
    op.execute("""REVOKE ALL ON public.platform_alembic_version FROM PUBLIC,ui47_app;
    GRANT SELECT ON public.platform_alembic_version TO ui47_app;
    CREATE TABLE public.platform_administrators(
      user_id integer PRIMARY KEY REFERENCES public.local_users(id) ON DELETE RESTRICT,
      state varchar(16) NOT NULL CHECK(state IN('active','revoked')),
      capabilities jsonb NOT NULL CHECK(jsonb_typeof(capabilities)='array' AND jsonb_array_length(capabilities) BETWEEN 1 AND 4)
        CHECK(capabilities ? 'directory:read')
        CHECK(capabilities <@ '["directory:read","admins:read","permissions:read","permissions:write"]'::jsonb));
    CREATE TABLE public.platform_entitlements(
      user_id integer NOT NULL REFERENCES public.platform_administrators(user_id) ON DELETE RESTRICT,
      company_id integer NOT NULL REFERENCES public.companies(id) ON DELETE RESTRICT,
      permission varchar(64) NOT NULL CHECK(permission IN('platform:company:read','companies:read','companies:update','assets:read','measurements:read','predictions:read','predictions:analyze','maintenance:write')),
      can_add boolean NOT NULL,can_remove boolean NOT NULL,
      CHECK(permission<>'platform:company:read' OR NOT(can_add OR can_remove)),PRIMARY KEY(user_id,company_id,permission));
    CREATE TABLE public.platform_sessions(
      secret_digest varchar(64) PRIMARY KEY REFERENCES public.application_sessions(secret_digest) ON DELETE CASCADE,
      user_id integer NOT NULL REFERENCES public.platform_administrators(user_id) ON DELETE RESTRICT);
    CREATE TABLE public.platform_admin_audit(
      id varchar(36) PRIMARY KEY,event varchar(32) NOT NULL CHECK(event IN('bootstrap','authority_revoked','permission_change')),
      actor_user_id integer NOT NULL REFERENCES public.local_users(id) ON DELETE RESTRICT,
      target_user_id integer NOT NULL REFERENCES public.local_users(id) ON DELETE RESTRICT,
      company_id integer REFERENCES public.companies(id) ON DELETE RESTRICT,
      occurred_at timestamptz NOT NULL,reason varchar(500) NOT NULL CHECK(length(btrim(reason)) BETWEEN 8 AND 500),
      details jsonb NOT NULL,CHECK(actor_user_id<>target_user_id));
    CREATE INDEX ix_platform_audit_company ON public.platform_admin_audit(company_id,occurred_at,id);
    CREATE FUNCTION public.admin01_audit_immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog
      AS $$ BEGIN RAISE EXCEPTION 'ADMIN01_AUDIT_IMMUTABLE'; END $$;
    CREATE TRIGGER admin01_audit_immutable BEFORE UPDATE OR DELETE ON public.platform_admin_audit FOR EACH ROW EXECUTE FUNCTION public.admin01_audit_immutable();
    ALTER TABLE public.platform_admin_audit ENABLE ALWAYS TRIGGER admin01_audit_immutable;
    REVOKE ALL ON FUNCTION public.admin01_audit_immutable() FROM PUBLIC;
    REVOKE ALL ON public.platform_administrators,public.platform_entitlements,public.platform_sessions,public.platform_admin_audit FROM PUBLIC,ui47_app;
    GRANT SELECT ON public.platform_administrators,public.platform_entitlements,public.platform_sessions TO ui47_app;
    GRANT INSERT ON public.platform_sessions TO ui47_app;""")
    op.execute((Path(__file__).resolve().parents[1]/'writer.sql').read_text(encoding='utf-8'))

def downgrade():raise RuntimeError('ADMIN01_RETENTION_REQUIRES_SEPARATE_APPROVAL')
