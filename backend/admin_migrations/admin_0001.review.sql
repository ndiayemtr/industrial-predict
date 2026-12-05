BEGIN;

CREATE TABLE public.platform_alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT platform_alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> admin_0001

REVOKE ALL ON public.platform_alembic_version FROM PUBLIC,ui47_app;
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
    GRANT INSERT ON public.platform_sessions TO ui47_app;;

-- Platform writer: independent of the unchanged RBAC-04.2 writer.
CREATE FUNCTION public.admin01_change_permissions(
 p_reference text,p_company integer,p_target integer,p_member integer,p_version bigint,
 p_add text[],p_remove text[],p_reason text,p_audit text)
RETURNS TABLE(next_version bigint,audit_event_id text,revoked_sessions integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $body$
DECLARE actor integer; stored public.application_sessions%%ROWTYPE; sampled timestamptz;
 member integer; v bigint; new_v bigint; additions text[]; removals text[]; n integer; affected integer;
 allowed constant text[]:=ARRAY['companies:read','companies:update','assets:read','measurements:read','predictions:read','predictions:analyze','maintenance:write'];
BEGIN
 IF p_reference IS NULL OR p_reference !~ '^[0-9a-f]{64}$' OR p_company IS NULL OR p_company<=0 OR p_target IS NULL OR p_target<=0
 OR p_member IS NULL OR p_member<=0 OR p_version IS NULL OR p_version<0 OR p_add IS NULL OR p_remove IS NULL
 OR cardinality(p_add)+cardinality(p_remove) NOT BETWEEN 1 AND 14 OR NOT(p_add<@allowed AND p_remove<@allowed)
 OR p_add&&p_remove OR array_position(p_add,NULL) IS NOT NULL OR array_position(p_remove,NULL) IS NOT NULL
 OR cardinality(p_add)<>(SELECT count(DISTINCT x) FROM unnest(p_add)x) OR cardinality(p_remove)<>(SELECT count(DISTINCT x) FROM unnest(p_remove)x)
 OR p_reason IS NULL OR length(p_reason) NOT BETWEEN 8 AND 500 OR p_reason<>btrim(p_reason) OR p_reason~'[[:cntrl:]]'
 OR p_audit IS NULL OR p_audit !~ '^[a-f0-9-]{36}$' THEN RAISE EXCEPTION 'ADMIN01_INVALID_REQUEST'; END IF;
 SELECT user_id INTO actor FROM public.application_sessions WHERE secret_digest=p_reference;
 IF actor IS NULL THEN RAISE EXCEPTION 'ADMIN01_SESSION_REQUIRED'; END IF;
 -- Scope admission before selecting a foreign target for locks.
 IF NOT EXISTS(SELECT 1 FROM public.platform_administrators a JOIN public.platform_entitlements e ON e.user_id=a.user_id
   WHERE a.user_id=actor AND a.state='active' AND a.capabilities ? 'permissions:write'
   AND e.company_id=p_company AND e.permission='platform:company:read') THEN RAISE EXCEPTION 'ADMIN01_FORBIDDEN'; END IF;
 IF actor=p_target THEN RAISE EXCEPTION 'ADMIN01_FORBIDDEN'; END IF;
 IF NOT EXISTS(SELECT 1 FROM public.company_memberships WHERE id=p_member AND company_id=p_company AND user_id=p_target AND role='company_admin')
 THEN RAISE EXCEPTION 'ADMIN01_TARGET_UNAVAILABLE'; END IF;
 PERFORM id FROM public.local_users WHERE id IN(actor,p_target) ORDER BY id FOR UPDATE;
 SELECT * INTO stored FROM public.application_sessions WHERE secret_digest=p_reference FOR UPDATE;
 sampled:=clock_timestamp();
 IF NOT FOUND OR stored.user_id<>actor OR stored.revoked_at IS NOT NULL OR stored.replaced_by IS NOT NULL
 OR stored.contract_version<>'b2b-session-v1' OR sampled<stored.last_activity_at OR sampled>=stored.absolute_expires_at
 OR sampled>=stored.last_activity_at+stored.idle_timeout_seconds*interval '1 second'
 OR NOT EXISTS(SELECT 1 FROM public.local_users WHERE id=actor AND state='active')
 OR NOT EXISTS(SELECT 1 FROM public.platform_sessions WHERE secret_digest=p_reference AND user_id=actor)
 THEN RAISE EXCEPTION 'ADMIN01_SESSION_REQUIRED'; END IF;
 IF sampled<stored.authenticated_at OR sampled-stored.authenticated_at>interval '10 minutes' THEN RAISE EXCEPTION 'ADMIN01_REAUTHENTICATION_REQUIRED'; END IF;
 PERFORM e.id FROM public.external_identities e JOIN public.local_credentials c ON c.external_identity_id=e.id AND c.user_id=e.user_id
 WHERE e.id=stored.external_identity_id AND e.user_id=actor AND e.issuer='urn:industrial-predict:local-password:v1' AND e.subject=c.credential_id::text FOR SHARE OF e,c;
 IF NOT FOUND THEN RAISE EXCEPTION 'ADMIN01_SESSION_REQUIRED'; END IF;
 PERFORM user_id FROM public.platform_administrators WHERE user_id=actor AND state='active' AND capabilities ? 'permissions:write' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'ADMIN01_FORBIDDEN'; END IF;
 PERFORM user_id FROM public.platform_entitlements WHERE user_id=actor AND company_id=p_company ORDER BY permission FOR SHARE;
 IF NOT EXISTS(SELECT 1 FROM public.platform_entitlements WHERE user_id=actor AND company_id=p_company AND permission='platform:company:read')
 OR EXISTS(SELECT 1 FROM unnest(p_add) x WHERE NOT EXISTS(SELECT 1 FROM public.platform_entitlements WHERE user_id=actor AND company_id=p_company AND permission=x AND can_add))
 OR EXISTS(SELECT 1 FROM unnest(p_remove) x WHERE NOT EXISTS(SELECT 1 FROM public.platform_entitlements WHERE user_id=actor AND company_id=p_company AND permission=x AND can_remove))
 THEN RAISE EXCEPTION 'ADMIN01_FORBIDDEN'; END IF;
 SELECT id INTO member FROM public.company_memberships WHERE id=p_member AND user_id=p_target AND company_id=p_company AND role='company_admin' AND state='active' FOR UPDATE;
 IF member IS NULL OR NOT EXISTS(SELECT 1 FROM public.local_users WHERE id=p_target AND state='active') THEN RAISE EXCEPTION 'ADMIN01_TARGET_UNAVAILABLE'; END IF;
 SELECT version INTO v FROM public.membership_permission_versions WHERE membership_id=member FOR UPDATE;
 v:=coalesce(v,0);
 IF v<>p_version THEN RAISE EXCEPTION 'ADMIN01_VERSION_CONFLICT'; END IF;
 SELECT coalesce(array_agg(x ORDER BY x),ARRAY[]::text[]) INTO additions FROM unnest(p_add)x WHERE NOT EXISTS(SELECT 1 FROM public.membership_permissions WHERE membership_id=member AND permission=x);
 SELECT coalesce(array_agg(x ORDER BY x),ARRAY[]::text[]) INTO removals FROM unnest(p_remove)x WHERE EXISTS(SELECT 1 FROM public.membership_permissions WHERE membership_id=member AND permission=x);
 IF cardinality(additions)+cardinality(removals)=0 THEN RETURN QUERY SELECT v,NULL::text,0; RETURN; END IF;
 DELETE FROM public.membership_permissions WHERE membership_id=member AND permission=ANY(removals);
 INSERT INTO public.membership_permissions(membership_id,permission,role) SELECT member,x,'company_admin' FROM unnest(additions)x;
 SELECT version INTO new_v FROM public.membership_permission_versions WHERE membership_id=member;
 IF new_v IS NULL OR new_v<=v THEN RAISE EXCEPTION 'ADMIN01_VERSION_UNAVAILABLE'; END IF;
 PERFORM secret_digest FROM public.application_sessions WHERE user_id=p_target AND revoked_at IS NULL ORDER BY secret_digest FOR UPDATE;
 sampled:=clock_timestamp();
 IF EXISTS(SELECT 1 FROM public.application_sessions WHERE user_id=p_target AND revoked_at IS NULL AND last_activity_at>sampled) THEN RAISE EXCEPTION 'ADMIN01_SESSION_CLOCK_MISMATCH'; END IF;
 UPDATE public.application_sessions SET revoked_at=sampled WHERE user_id=p_target AND revoked_at IS NULL;
 GET DIAGNOSTICS n=ROW_COUNT;
 INSERT INTO public.platform_admin_audit(id,event,actor_user_id,target_user_id,company_id,occurred_at,reason,details)
 VALUES(p_audit,'permission_change',actor,p_target,p_company,sampled,p_reason,
 jsonb_build_object('policyVersion','platform-administration-v1','membershipId',member,'previousVersion',v,'nextVersion',new_v,'added',additions,'removed',removals,'revokedSessions',n));
 sampled:=clock_timestamp();
 IF sampled>=stored.absolute_expires_at OR sampled>=stored.last_activity_at+stored.idle_timeout_seconds*interval '1 second'
 OR sampled-stored.authenticated_at>interval '10 minutes' THEN RAISE EXCEPTION 'ADMIN01_REAUTHENTICATION_REQUIRED'; END IF;
 RETURN QUERY SELECT new_v,p_audit,n;
END $body$;
REVOKE ALL ON FUNCTION public.admin01_change_permissions(text,integer,integer,integer,bigint,text[],text[],text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.admin01_change_permissions(text,integer,integer,integer,bigint,text[],text[],text,text) TO ui47_app;

-- Locks only: runtime retains SELECT-only authority access. No authorization result is accepted from this helper.
CREATE FUNCTION public.admin01_lock_authority(p_user integer) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $locks$
BEGIN
 IF p_user IS NULL OR p_user<=0 THEN RAISE EXCEPTION 'ADMIN01_INVALID_REQUEST'; END IF;
 PERFORM user_id FROM public.platform_administrators WHERE user_id=p_user FOR SHARE;
 PERFORM user_id FROM public.platform_entitlements WHERE user_id=p_user ORDER BY company_id,permission FOR SHARE;
END $locks$;
REVOKE ALL ON FUNCTION public.admin01_lock_authority(integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.admin01_lock_authority(integer) TO ui47_app;;

INSERT INTO public.platform_alembic_version (version_num) VALUES ('admin_0001') RETURNING public.platform_alembic_version.version_num;

-- Review only. Apply through the explicitly approved ADMIN-01 launcher.
ROLLBACK;
