-- RBAC-04.2 bounded writer. Loaded only by the explicitly guarded migration.
CREATE FUNCTION public.rbac042_change_permissions_v1(
    p_reference text, p_company integer, p_target integer, p_version bigint,
    p_add text[], p_remove text[], p_reason text, p_audit uuid)
RETURNS TABLE(next_version bigint, audit_event_id uuid, revoked_sessions integer)
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $writer$
DECLARE actor integer; actor_member integer; target_member integer; target_role text;
        stored public.application_sessions%ROWTYPE; current_version bigint; sampled timestamptz;
        v_added text[]; v_removed text[]; new_version bigint; affected integer; session_count integer; lock_target boolean;
        delegated constant text[] := ARRAY['companies:read','companies:update','assets:read','measurements:read',
            'predictions:read','predictions:analyze','maintenance:write'];
BEGIN
    IF p_reference IS NULL OR p_reference !~ '^[0-9a-f]{64}$' OR p_company IS NULL OR p_company <= 0
       OR p_target IS NULL OR p_target <= 0 OR p_version IS NULL OR p_version < 0 OR p_audit IS NULL
       OR p_add IS NULL OR p_remove IS NULL OR cardinality(p_add) + cardinality(p_remove) NOT BETWEEN 1 AND 14
       OR array_position(p_add,NULL) IS NOT NULL OR array_position(p_remove,NULL) IS NOT NULL
       OR NOT (p_add <@ delegated AND p_remove <@ delegated) OR p_add && p_remove
       OR cardinality(p_add) <> (SELECT count(DISTINCT x) FROM unnest(p_add) x)
       OR cardinality(p_remove) <> (SELECT count(DISTINCT x) FROM unnest(p_remove) x)
       OR p_reason IS NULL OR length(p_reason) NOT BETWEEN 8 AND 500 OR p_reason <> btrim(p_reason)
       OR p_reason ~ '[[:cntrl:]]' THEN
        RAISE EXCEPTION USING ERRCODE='P0001', MESSAGE='RBAC042_INVALID_REQUEST';
    END IF;
    SELECT user_id INTO actor FROM public.application_sessions WHERE secret_digest=p_reference;
    IF actor IS NULL THEN RAISE EXCEPTION 'RBAC042_SESSION_REQUIRED'; END IF;
    -- Hints only choose lock candidates; all authority/session checks below
    -- remain mandatory after locking. Never lock an arbitrary foreign user.
    SELECT EXISTS (SELECT 1 FROM public.company_memberships a JOIN public.company_memberships t
        ON t.company_id=a.company_id
        WHERE a.user_id=actor AND a.company_id=p_company AND a.state='active' AND a.role='company_admin'
          AND t.user_id=p_target
          AND EXISTS(SELECT 1 FROM public.membership_permissions WHERE membership_id=a.id AND permission='memberships:manage')
          AND EXISTS(SELECT 1 FROM public.membership_permissions WHERE membership_id=a.id AND permission='permissions:manage')) INTO lock_target;
    -- Same ordering as the Python writer and the session store: users first.
    PERFORM id FROM public.local_users WHERE id=actor OR lock_target AND id=p_target ORDER BY id FOR UPDATE;
    SELECT * INTO stored FROM public.application_sessions WHERE secret_digest=p_reference FOR UPDATE;
    sampled := clock_timestamp();
    IF NOT FOUND OR stored.user_id <> actor OR stored.revoked_at IS NOT NULL OR stored.replaced_by IS NOT NULL
       OR stored.contract_version <> 'b2b-session-v1' OR sampled < stored.last_activity_at
       OR sampled >= stored.absolute_expires_at
       OR sampled >= stored.last_activity_at + stored.idle_timeout_seconds * interval '1 second'
       OR NOT EXISTS (SELECT 1 FROM public.local_users WHERE id=actor AND state='active') THEN
        RAISE EXCEPTION 'RBAC042_SESSION_REQUIRED';
    END IF;
    PERFORM e.id FROM public.external_identities e JOIN public.local_credentials c
        ON c.external_identity_id=e.id AND c.user_id=e.user_id
        WHERE e.id=stored.external_identity_id AND e.user_id=actor
          AND e.issuer='urn:industrial-predict:local-password:v1' AND e.subject=c.credential_id::text
        FOR SHARE OF e,c;
    IF NOT FOUND THEN RAISE EXCEPTION 'RBAC042_SESSION_REQUIRED'; END IF;
    SELECT id INTO actor_member FROM public.company_memberships
        WHERE user_id=actor AND company_id=p_company AND state='active' AND role='company_admin' FOR UPDATE;
    IF actor_member IS NULL OR NOT EXISTS (SELECT 1 FROM public.membership_permissions
        WHERE membership_id=actor_member AND permission='memberships:manage' AND role='company_admin')
       OR NOT EXISTS (SELECT 1 FROM public.membership_permissions
        WHERE membership_id=actor_member AND permission='permissions:manage' AND role='company_admin') THEN
        RAISE EXCEPTION 'RBAC042_FORBIDDEN';
    END IF;
    IF actor=p_target THEN RAISE EXCEPTION 'RBAC042_FORBIDDEN'; END IF;
    IF NOT lock_target THEN RAISE EXCEPTION 'RBAC042_TARGET_UNAVAILABLE'; END IF;
    SELECT id,role INTO target_member,target_role FROM public.company_memberships
        WHERE user_id=p_target AND company_id=p_company FOR UPDATE;
    IF target_member IS NULL THEN RAISE EXCEPTION 'RBAC042_TARGET_UNAVAILABLE'; END IF;
    IF NOT EXISTS (SELECT 1 FROM public.local_users WHERE id=p_target AND state='active')
       OR NOT EXISTS (SELECT 1 FROM public.company_memberships WHERE id=target_member AND state='active') THEN
        RAISE EXCEPTION 'RBAC042_TARGET_INACTIVE';
    END IF;
    IF EXISTS (SELECT 1 FROM unnest(p_add || p_remove) AS rights(permission)
        WHERE NOT EXISTS (SELECT 1 FROM public.membership_permissions
            WHERE membership_id=actor_member AND permission=rights.permission AND role='company_admin')
          OR NOT (permission IN ('companies:read','assets:read','measurements:read','predictions:read')
              OR target_role IN ('technician','company_admin') AND permission='maintenance:write'
              OR target_role='company_admin' AND permission IN ('companies:update','predictions:analyze'))) THEN
        RAISE EXCEPTION 'RBAC042_FORBIDDEN';
    END IF;
    SELECT version INTO current_version FROM public.membership_permission_versions
        WHERE membership_id=target_member FOR UPDATE;
    current_version := coalesce(current_version,0);
    IF current_version<>p_version THEN RAISE EXCEPTION 'RBAC042_VERSION_CONFLICT'; END IF;
    SELECT coalesce(array_agg(x ORDER BY x),ARRAY[]::text[]) INTO v_added FROM unnest(p_add) x
        WHERE NOT EXISTS (SELECT 1 FROM public.membership_permissions WHERE membership_id=target_member AND permission=x);
    SELECT coalesce(array_agg(x ORDER BY x),ARRAY[]::text[]) INTO v_removed FROM unnest(p_remove) x
        WHERE EXISTS (SELECT 1 FROM public.membership_permissions WHERE membership_id=target_member AND permission=x);
    IF cardinality(v_added)+cardinality(v_removed)=0 THEN
        RETURN QUERY SELECT current_version,NULL::uuid,0; RETURN;
    END IF;
    DELETE FROM public.membership_permissions WHERE membership_id=target_member AND permission=ANY(v_removed);
    INSERT INTO public.membership_permissions(membership_id,permission,role)
        SELECT target_member,x,target_role FROM unnest(v_added) x;
    -- Triggers increment the version for every effective mutation, never a no-op.
    SELECT version INTO new_version FROM public.membership_permission_versions WHERE membership_id=target_member;
    IF new_version IS NULL OR new_version<=current_version THEN RAISE EXCEPTION 'RBAC042_VERSION_UNAVAILABLE'; END IF;
    PERFORM secret_digest FROM public.application_sessions WHERE user_id=p_target AND revoked_at IS NULL
        ORDER BY secret_digest FOR UPDATE;
    sampled := clock_timestamp();
    IF EXISTS (SELECT 1 FROM public.application_sessions WHERE user_id=p_target AND revoked_at IS NULL
               AND last_activity_at>sampled) THEN RAISE EXCEPTION 'RBAC042_SESSION_CLOCK_MISMATCH'; END IF;
    SELECT count(*) INTO session_count FROM public.application_sessions WHERE user_id=p_target AND revoked_at IS NULL;
    INSERT INTO public.permission_change_audit(id,company_id,actor_user_id,target_user_id,membership_id,
        policy_version,previous_version,next_version,added,removed,reason,occurred_at,revoked_sessions)
        VALUES(p_audit,p_company,actor,p_target,target_member,'professional-permission-delegation-v1',
               current_version,new_version,v_added,v_removed,p_reason,sampled,session_count);
    UPDATE public.application_sessions SET revoked_at=sampled WHERE user_id=p_target AND revoked_at IS NULL;
    GET DIAGNOSTICS affected = ROW_COUNT;
    IF affected<>session_count THEN RAISE EXCEPTION 'RBAC042_REVOCATION_MISMATCH'; END IF;
    -- Recheck actor expiry after all waits, before returning to outer commit.
    sampled := clock_timestamp();
    IF sampled>=stored.absolute_expires_at
       OR sampled>=stored.last_activity_at+stored.idle_timeout_seconds*interval '1 second' THEN
        RAISE EXCEPTION 'RBAC042_SESSION_REQUIRED';
    END IF;
    RETURN QUERY SELECT new_version,p_audit,affected;
END;
$writer$;
REVOKE ALL ON FUNCTION public.rbac042_change_permissions_v1(text,integer,integer,bigint,text[],text[],text,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.rbac042_change_permissions_v1(text,integer,integer,bigint,text[],text[],text,uuid) TO ui47_app;
-- Only read revision metadata. No permission INSERT/DELETE or audit UPDATE/DELETE grants.
GRANT SELECT(membership_id,version) ON public.membership_permission_versions TO ui47_app;
