CREATE OR REPLACE FUNCTION public.ing012_manage_source_v1(
  p_reference text, p_company integer, p_action text, p_id text,
  p_expected integer, p_config jsonb, p_digest text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $ingmanage$
DECLARE stored public.application_sessions%ROWTYPE; actor integer; member integer;
  sampled timestamptz; old_source public.ingestion_sources%ROWTYPE; item record;
  required constant text[] := ARRAY['companies:read','assets:read','measurements:read','memberships:manage','permissions:manage'];
BEGIN
  IF p_reference IS NULL OR p_reference !~ '^[0-9a-f]{64}$' OR p_company IS NULL OR p_company<=0
    OR p_action IS NULL OR p_action NOT IN ('create','rotate','revoke')
    OR p_id IS NULL OR p_id !~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    OR p_expected IS NULL OR p_expected<0
    OR (p_action<>'revoke' AND (p_digest IS NULL OR p_digest !~ '^[0-9a-f]{64}$'))
  THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_MANAGEMENT_FORBIDDEN'; END IF;
  SELECT * INTO stored FROM public.application_sessions WHERE secret_digest=p_reference FOR SHARE;
  sampled:=clock_timestamp(); actor:=stored.user_id;
  IF NOT FOUND OR stored.revoked_at IS NOT NULL OR stored.replaced_by IS NOT NULL
    OR stored.contract_version<>'b2b-session-v1' OR sampled<stored.last_activity_at
    OR sampled>=stored.absolute_expires_at
    OR sampled>=stored.last_activity_at+stored.idle_timeout_seconds*interval '1 second'
  THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_SESSION_REQUIRED'; END IF;
  PERFORM u.id FROM public.local_users u WHERE u.id=actor AND u.state='active' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_SESSION_REQUIRED'; END IF;
  PERFORM e.id FROM public.external_identities e JOIN public.local_credentials c
    ON c.external_identity_id=e.id AND c.user_id=e.user_id WHERE e.id=stored.external_identity_id
    AND e.user_id=actor AND e.issuer='urn:industrial-predict:local-password:v1' AND e.subject=c.credential_id::text FOR SHARE OF e,c;
  IF NOT FOUND THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_SESSION_REQUIRED'; END IF;
  SELECT id INTO member FROM public.company_memberships WHERE user_id=actor AND company_id=p_company
    AND state='active' AND role='company_admin' FOR SHARE;
  IF member IS NULL THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_MANAGEMENT_FORBIDDEN'; END IF;
  PERFORM permission FROM public.membership_permissions WHERE membership_id=member ORDER BY permission FOR SHARE;
  IF EXISTS (SELECT 1 FROM unnest(required) r WHERE NOT EXISTS (SELECT 1 FROM public.membership_permissions
    WHERE membership_id=member AND role='company_admin' AND permission=r))
  THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_MANAGEMENT_FORBIDDEN'; END IF;
  IF p_action='create' THEN
    IF p_expected<>0 OR p_config IS NULL OR p_config->>'company_id' IS DISTINCT FROM p_company::text
      OR jsonb_typeof(p_config->'mapping') IS DISTINCT FROM 'object'
      OR jsonb_typeof(p_config->'permissions') IS DISTINCT FROM 'array'
      OR length(p_config->>'name') NOT BETWEEN 1 AND 150
      OR NOT (p_config->'permissions' <@ '["measurements:ingest","ingestion:read"]'::jsonb)
      OR COALESCE(p_config->>'access_mode','API_CSV') NOT IN ('API_CSV','CSV_ONLY')
      OR (CASE WHEN p_config->>'access_mode'='CSV_ONLY'
        THEN jsonb_array_length(p_config->'permissions')<>0 OR p_digest<>repeat('0',64)
        ELSE jsonb_array_length(p_config->'permissions') NOT BETWEEN 1 AND 2 END)
      OR (SELECT count(*) FROM jsonb_each(p_config->'mapping')) NOT BETWEEN 1 AND 100
    THEN RAISE EXCEPTION 'INGESTION_SOURCE_CONFIG_INVALID'; END IF;
    FOR item IN SELECT key,value FROM jsonb_each(p_config->'mapping') ORDER BY (value->>'sensor_id')::integer LOOP
      PERFORM pg_advisory_xact_lock(71012,(item.value->>'sensor_id')::integer);
      PERFORM s.id FROM public.sensors s JOIN public.equipments e ON e.id=s.equipment_id JOIN public.sites t ON t.id=e.site_id
        WHERE s.id=(item.value->>'sensor_id')::integer AND t.company_id=p_company
          AND s.status='active' AND s.unit=item.value->>'unit' FOR SHARE OF s,e,t;
      IF NOT FOUND THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_SOURCE_SCOPE_INVALID'; END IF;
    END LOOP;
    INSERT INTO public.ingestion_sources(id,company_id,name,secret_digest,version,config,created_at,revoked_at,audit)
      VALUES(p_id,p_company,p_config->>'name',p_digest,1,p_config::json,sampled,NULL,
        json_build_array(json_build_object('action','PROVISION','actor','user:'||actor,'at',sampled,'version',1)));
  ELSE
    SELECT * INTO old_source FROM public.ingestion_sources WHERE id=p_id AND company_id=p_company FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION USING ERRCODE='P0002', MESSAGE='INGESTION_SOURCE_UNAVAILABLE'; END IF;
    IF old_source.revoked_at IS NOT NULL OR old_source.version<>p_expected
    THEN RAISE EXCEPTION USING ERRCODE='40001', MESSAGE='INGESTION_SOURCE_CONFLICT'; END IF;
    IF p_action='rotate' AND old_source.config->>'access_mode'='CSV_ONLY'
    THEN RAISE EXCEPTION USING ERRCODE='42501', MESSAGE='INGESTION_CSV_SOURCE_NO_CREDENTIAL'; END IF;
    UPDATE public.ingestion_sources SET version=version+1,
      secret_digest=CASE WHEN p_action='rotate' THEN p_digest ELSE secret_digest END,
      revoked_at=CASE WHEN p_action='revoke' THEN sampled ELSE NULL END,
      audit=(audit::jsonb||jsonb_build_array(jsonb_build_object('action',upper(p_action),'actor','user:'||actor,'at',sampled,'version',version+1)))::json
      WHERE id=p_id AND company_id=p_company;
  END IF;
END;
$ingmanage$;
REVOKE ALL ON FUNCTION public.ing012_manage_source_v1(text,integer,text,text,integer,jsonb,text) FROM PUBLIC;
