-- Offline AUTH-LOCAL-01B plan; no execution or approval implied.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '15s';
DO $target$ BEGIN
      IF current_user <> 'ui47_migrator' OR current_database() <> 'industrial_predict_dev'
        OR (SELECT oid FROM pg_database WHERE datname=current_database()) <> 16384
        OR current_setting('server_version_num') <> '170010'
        OR current_setting('cluster_name') <> 'industrial-predict-development'
        OR current_setting('app.development_instance_id',true) IS DISTINCT FROM 'fb3284bd-fb7b-4c22-b620-96a1564b1d0c'
        OR (SELECT system_identifier::text FROM pg_control_system()) <> '7697614558579179559'
        OR (SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()) IS DISTINCT FROM true
        OR (SELECT version_num FROM public.alembic_version) IS DISTINCT FROM 'b2b_0002_analyze'
      THEN RAISE EXCEPTION 'LOCAL_AUTH_DESTINATION_REJECTED'; END IF;
      IF to_regclass('public.local_credentials') IS NOT NULL OR to_regclass('public.local_login_buckets') IS NOT NULL
      THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLES_ALREADY_PRESENT'; END IF;
      IF (SELECT array_agg(tablename::text ORDER BY tablename) FROM pg_tables WHERE schemaname='public')
          IS DISTINCT FROM ARRAY['alembic_version','application_sessions','companies','company_memberships','equipments','external_identities','local_users','maintenance_recommendations','maintenance_records','measurements','membership_permissions','oidc_transactions','prediction_records','sensors','sites']::text[]
        OR EXISTS (SELECT 1 FROM pg_tables WHERE schemaname='public' AND tableowner<>'ui47_migrator')
      THEN RAISE EXCEPTION 'LOCAL_AUTH_BASE_TABLES_REJECTED'; END IF;
    END; $target$;
-- Named-role ACL assertion: b2b-auth-candidate; session identity remains ui47_migrator.
DO $acl$
DECLARE
  target_role constant text := 'ui47_app';
  item record;
  relation_name text;
  column_name text;
  privilege_name text;
  expected_columns text[];
BEGIN
  IF current_user <> 'ui47_migrator' THEN RAISE EXCEPTION 'Owner connection required'; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE oid=to_regrole(target_role)
      AND NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls))
    THEN RAISE EXCEPTION 'Missing or excessive application role'; END IF;
  IF EXISTS (SELECT 1 FROM pg_catalog.pg_auth_members WHERE member=to_regrole(target_role))
    THEN RAISE EXCEPTION 'Inherited or switchable roles forbidden'; END IF;
  FOR item IN SELECT * FROM (VALUES
    ('local_users',ARRAY['id','state']::text[],ARRAY[]::text[],ARRAY['id','state']::text[],ARRAY[]::text[],ARRAY[]::text[],ARRAY[]::text[]),
    ('external_identities',ARRAY['id','user_id','issuer','subject']::text[],ARRAY[]::text[],ARRAY['id','user_id','issuer','subject']::text[],ARRAY[]::text[],ARRAY[]::text[],ARRAY[]::text[]),
    ('company_memberships',ARRAY['id','user_id','company_id','state','role']::text[],ARRAY[]::text[],ARRAY['id','user_id','company_id','state','role']::text[],ARRAY[]::text[],ARRAY[]::text[],ARRAY[]::text[]),
    ('membership_permissions',ARRAY['membership_id','permission','role']::text[],ARRAY[]::text[],ARRAY['membership_id','permission','role']::text[],ARRAY[]::text[],ARRAY[]::text[],ARRAY[]::text[]),
    ('application_sessions',ARRAY['secret_digest','csrf_digest','user_id','external_identity_id','authenticated_at','created_at','last_activity_at','absolute_expires_at','idle_timeout_seconds','absolute_timeout_seconds','revoked_at','replaced_by','contract_version']::text[],ARRAY[]::text[],ARRAY['secret_digest','csrf_digest','user_id','external_identity_id','authenticated_at','created_at','last_activity_at','absolute_expires_at','idle_timeout_seconds','absolute_timeout_seconds','revoked_at','replaced_by','contract_version']::text[],ARRAY['secret_digest','csrf_digest','user_id','external_identity_id','authenticated_at','created_at','last_activity_at','absolute_expires_at','idle_timeout_seconds','absolute_timeout_seconds','revoked_at','replaced_by','contract_version']::text[],ARRAY['last_activity_at','revoked_at','replaced_by']::text[],ARRAY[]::text[]),
    ('oidc_transactions',ARRAY['transaction_id','state_digest','browser_binding_digest','policy_digest','nonce','code_verifier','issuer','client_id','callback_url','return_target','created_at','expires_at','contract_version']::text[],ARRAY['DELETE']::text[],ARRAY['transaction_id','state_digest','browser_binding_digest','policy_digest','nonce','code_verifier','issuer','client_id','callback_url','return_target','created_at','expires_at','contract_version']::text[],ARRAY['transaction_id','state_digest','browser_binding_digest','policy_digest','nonce','code_verifier','issuer','client_id','callback_url','return_target','created_at','expires_at','contract_version']::text[],ARRAY[]::text[],ARRAY[]::text[])
  ) AS expected(table_name,all_columns,table_rights,select_columns,insert_columns,update_columns,reference_columns)
  LOOP
    relation_name := 'public.' || item.table_name;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_class WHERE oid=to_regclass(relation_name)
        AND relowner='ui47_migrator'::regrole AND relkind='r' AND NOT relrowsecurity AND NOT relforcerowsecurity)
      THEN RAISE EXCEPTION 'Unexpected B2B owner or relation policy: %', relation_name; END IF;
    IF (SELECT array_agg(attname::text ORDER BY attnum) FROM pg_catalog.pg_attribute
        WHERE attrelid=to_regclass(relation_name) AND attnum>0 AND NOT attisdropped)
        IS DISTINCT FROM item.all_columns
      THEN RAISE EXCEPTION 'B2B column shape mismatch: %', relation_name; END IF;
    IF EXISTS (SELECT 1 FROM (
        SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_class c
          CROSS JOIN LATERAL aclexplode(c.relacl) x WHERE c.oid=to_regclass(relation_name)
        UNION ALL
        SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_attribute a
          CROSS JOIN LATERAL aclexplode(a.attacl) x WHERE a.attrelid=to_regclass(relation_name) AND a.attnum>0
      ) grants WHERE grantee=0 OR (grantee=to_regrole(target_role)
        AND (is_grantable OR grantor<>'ui47_migrator'::regrole)))
      THEN RAISE EXCEPTION 'Unsafe B2B ACL provenance: %', relation_name; END IF;
    FOREACH privilege_name IN ARRAY ARRAY['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER','MAINTAIN']::text[] LOOP
      IF has_table_privilege(target_role,relation_name,privilege_name)
          IS DISTINCT FROM (privilege_name=ANY(item.table_rights))
        THEN RAISE EXCEPTION 'B2B table ACL mismatch: % %', relation_name,privilege_name; END IF;
    END LOOP;
    FOREACH column_name IN ARRAY item.all_columns LOOP
      FOREACH privilege_name IN ARRAY ARRAY['SELECT','INSERT','UPDATE','REFERENCES']::text[] LOOP
        expected_columns := CASE privilege_name
          WHEN 'SELECT' THEN item.select_columns WHEN 'INSERT' THEN item.insert_columns
          WHEN 'UPDATE' THEN item.update_columns WHEN 'REFERENCES' THEN item.reference_columns END;
        IF has_column_privilege(target_role,relation_name,column_name,privilege_name)
            IS DISTINCT FROM (column_name=ANY(expected_columns))
          THEN RAISE EXCEPTION 'B2B column ACL mismatch: % % %', relation_name,column_name,privilege_name; END IF;
      END LOOP;
    END LOOP;
  END LOOP;
END; $acl$;
DO $locks$ BEGIN
  IF (SELECT count(*) FROM pg_catalog.pg_roles WHERE rolname='ui47_b2b_lock_owner' AND NOT (rolcanlogin OR rolinherit OR rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)) IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'B2B lock contract mismatch: lock owner'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_auth_members WHERE member='ui47_b2b_lock_owner'::regrole OR roleid='ui47_b2b_lock_owner'::regrole) IS DISTINCT FROM 0 THEN RAISE EXCEPTION 'B2B lock contract mismatch: lock owner memberships'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_namespace WHERE nspname='b2b_lock' AND nspowner='ui47_migrator'::regrole) IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'B2B lock contract mismatch: lock schema owner'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_namespace n CROSS JOIN LATERAL aclexplode(n.nspacl) x WHERE n.nspname='b2b_lock' AND (x.grantee=0 OR (x.grantee='ui47_app'::regrole AND x.is_grantable))) IS DISTINCT FROM 0 THEN RAISE EXCEPTION 'B2B lock contract mismatch: lock schema public/delegation'; END IF;
  IF (SELECT has_schema_privilege('ui47_app','b2b_lock','USAGE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: lock schema usage'; END IF;
  IF (SELECT has_schema_privilege('ui47_app','b2b_lock','CREATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: lock schema create'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc WHERE pronamespace='b2b_lock'::regnamespace) IS DISTINCT FROM 5 THEN RAISE EXCEPTION 'B2B lock contract mismatch: lock function count'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_language l ON l.oid=p.prolang
            WHERE p.oid=to_regprocedure('b2b_lock.lock_user_v1(integer)') AND p.proowner='ui47_b2b_lock_owner'::regrole AND p.prosecdef
            AND p.provolatile='v' AND p.proparallel='u' AND p.prokind='f' AND p.proretset AND NOT p.proisstrict
            AND NOT p.proleakproof AND l.lanname='plpgsql'
            AND p.pronargdefaults=0 AND p.provariadic=0 AND p.proargnames=ARRAY['p_user_id','state']::text[]
            AND p.proconfig=ARRAY['search_path=pg_catalog, pg_temp']::text[]
            AND pg_catalog.pg_get_function_result(p.oid)='TABLE(state text)'
            AND pg_catalog.encode(pg_catalog.sha256(pg_catalog.convert_to(p.prosrc,'UTF8')),'hex')='5089ed5b36aa11c87cd77551fa2700e9717e475bb80810fdebf6a03a80103b58') IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_user_v1(integer)'; END IF;
  IF (SELECT has_function_privilege('ui47_app','b2b_lock.lock_user_v1(integer)','EXECUTE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_user_v1(integer) execute'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p CROSS JOIN LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) x
            WHERE p.oid=to_regprocedure('b2b_lock.lock_user_v1(integer)') AND NOT (
              (x.grantee='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE') OR
              (x.grantee='ui47_migrator'::regrole AND x.grantor='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE' AND x.is_grantable) OR
              (x.grantee='ui47_app'::regrole AND x.grantor='ui47_migrator'::regrole AND x.privilege_type='EXECUTE' AND NOT x.is_grantable))) IS DISTINCT FROM 0 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_user_v1(integer) ACL'; END IF;
  IF (SELECT has_function_privilege('ui47_migrator','b2b_lock.lock_user_v1(integer)','EXECUTE WITH GRANT OPTION')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_user_v1(integer) migrator delegation'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_language l ON l.oid=p.prolang
            WHERE p.oid=to_regprocedure('b2b_lock.lock_external_identity_v1(integer,integer,text,text)') AND p.proowner='ui47_b2b_lock_owner'::regrole AND p.prosecdef
            AND p.provolatile='v' AND p.proparallel='u' AND p.prokind='f' AND p.proretset AND NOT p.proisstrict
            AND NOT p.proleakproof AND l.lanname='plpgsql'
            AND p.pronargdefaults=0 AND p.provariadic=0 AND p.proargnames=ARRAY['p_user_id','p_external_id','p_issuer','p_subject','id','issuer','subject']::text[]
            AND p.proconfig=ARRAY['search_path=pg_catalog, pg_temp']::text[]
            AND pg_catalog.pg_get_function_result(p.oid)='TABLE(id integer, issuer text, subject text)'
            AND pg_catalog.encode(pg_catalog.sha256(pg_catalog.convert_to(p.prosrc,'UTF8')),'hex')='9479d7977325e15ef91e5496cd8d9b8a3729cb6afce4677887372935486b91a5') IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_external_identity_v1(integer,integer,text,text)'; END IF;
  IF (SELECT has_function_privilege('ui47_app','b2b_lock.lock_external_identity_v1(integer,integer,text,text)','EXECUTE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_external_identity_v1(integer,integer,text,text) execute'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p CROSS JOIN LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) x
            WHERE p.oid=to_regprocedure('b2b_lock.lock_external_identity_v1(integer,integer,text,text)') AND NOT (
              (x.grantee='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE') OR
              (x.grantee='ui47_migrator'::regrole AND x.grantor='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE' AND x.is_grantable) OR
              (x.grantee='ui47_app'::regrole AND x.grantor='ui47_migrator'::regrole AND x.privilege_type='EXECUTE' AND NOT x.is_grantable))) IS DISTINCT FROM 0 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_external_identity_v1(integer,integer,text,text) ACL'; END IF;
  IF (SELECT has_function_privilege('ui47_migrator','b2b_lock.lock_external_identity_v1(integer,integer,text,text)','EXECUTE WITH GRANT OPTION')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_external_identity_v1(integer,integer,text,text) migrator delegation'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_language l ON l.oid=p.prolang
            WHERE p.oid=to_regprocedure('b2b_lock.lock_memberships_v1(integer)') AND p.proowner='ui47_b2b_lock_owner'::regrole AND p.prosecdef
            AND p.provolatile='v' AND p.proparallel='u' AND p.prokind='f' AND p.proretset AND NOT p.proisstrict
            AND NOT p.proleakproof AND l.lanname='plpgsql'
            AND p.pronargdefaults=0 AND p.provariadic=0 AND p.proargnames=ARRAY['p_user_id','id','user_id','company_id','state','role']::text[]
            AND p.proconfig=ARRAY['search_path=pg_catalog, pg_temp']::text[]
            AND pg_catalog.pg_get_function_result(p.oid)='TABLE(id integer, user_id integer, company_id integer, state text, role text)'
            AND pg_catalog.encode(pg_catalog.sha256(pg_catalog.convert_to(p.prosrc,'UTF8')),'hex')='167455a168274e4bfa3b0d8250560db0ce11067f3b1af33c7e24979c9aac87bd') IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_memberships_v1(integer)'; END IF;
  IF (SELECT has_function_privilege('ui47_app','b2b_lock.lock_memberships_v1(integer)','EXECUTE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_memberships_v1(integer) execute'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p CROSS JOIN LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) x
            WHERE p.oid=to_regprocedure('b2b_lock.lock_memberships_v1(integer)') AND NOT (
              (x.grantee='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE') OR
              (x.grantee='ui47_migrator'::regrole AND x.grantor='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE' AND x.is_grantable) OR
              (x.grantee='ui47_app'::regrole AND x.grantor='ui47_migrator'::regrole AND x.privilege_type='EXECUTE' AND NOT x.is_grantable))) IS DISTINCT FROM 0 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_memberships_v1(integer) ACL'; END IF;
  IF (SELECT has_function_privilege('ui47_migrator','b2b_lock.lock_memberships_v1(integer)','EXECUTE WITH GRANT OPTION')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_memberships_v1(integer) migrator delegation'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_language l ON l.oid=p.prolang
            WHERE p.oid=to_regprocedure('b2b_lock.lock_membership_permissions_v1(integer,integer)') AND p.proowner='ui47_b2b_lock_owner'::regrole AND p.prosecdef
            AND p.provolatile='v' AND p.proparallel='u' AND p.prokind='f' AND p.proretset AND NOT p.proisstrict
            AND NOT p.proleakproof AND l.lanname='plpgsql'
            AND p.pronargdefaults=0 AND p.provariadic=0 AND p.proargnames=ARRAY['p_user_id','p_membership_id','permission','role']::text[]
            AND p.proconfig=ARRAY['search_path=pg_catalog, pg_temp']::text[]
            AND pg_catalog.pg_get_function_result(p.oid)='TABLE(permission text, role text)'
            AND pg_catalog.encode(pg_catalog.sha256(pg_catalog.convert_to(p.prosrc,'UTF8')),'hex')='9e2227b3a60787373ae3ffcb1ee2b15b02aa21f10758446d08e4b04da4454059') IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_membership_permissions_v1(integer,integer)'; END IF;
  IF (SELECT has_function_privilege('ui47_app','b2b_lock.lock_membership_permissions_v1(integer,integer)','EXECUTE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_membership_permissions_v1(integer,integer) execute'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p CROSS JOIN LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) x
            WHERE p.oid=to_regprocedure('b2b_lock.lock_membership_permissions_v1(integer,integer)') AND NOT (
              (x.grantee='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE') OR
              (x.grantee='ui47_migrator'::regrole AND x.grantor='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE' AND x.is_grantable) OR
              (x.grantee='ui47_app'::regrole AND x.grantor='ui47_migrator'::regrole AND x.privilege_type='EXECUTE' AND NOT x.is_grantable))) IS DISTINCT FROM 0 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_membership_permissions_v1(integer,integer) ACL'; END IF;
  IF (SELECT has_function_privilege('ui47_migrator','b2b_lock.lock_membership_permissions_v1(integer,integer)','EXECUTE WITH GRANT OPTION')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_membership_permissions_v1(integer,integer) migrator delegation'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_language l ON l.oid=p.prolang
            WHERE p.oid=to_regprocedure('b2b_lock.lock_oidc_transaction_v1(text,text,text,text,timestamp with time zone)') AND p.proowner='ui47_b2b_lock_owner'::regrole AND p.prosecdef
            AND p.provolatile='v' AND p.proparallel='u' AND p.prokind='f' AND p.proretset AND NOT p.proisstrict
            AND NOT p.proleakproof AND l.lanname='plpgsql'
            AND p.pronargdefaults=0 AND p.provariadic=0 AND p.proargnames=ARRAY['p_state_digest','p_browser_binding_digest','p_policy_digest','p_contract_version','p_now','transaction_id']::text[]
            AND p.proconfig=ARRAY['search_path=pg_catalog, pg_temp']::text[]
            AND pg_catalog.pg_get_function_result(p.oid)='TABLE(transaction_id text)'
            AND pg_catalog.encode(pg_catalog.sha256(pg_catalog.convert_to(p.prosrc,'UTF8')),'hex')='ba755fbf2f7c0a6a2412ef38415d2be316d9d18fbcd60150f1311154dd4069af') IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_oidc_transaction_v1(text,text,text,text,timestamp with time zone)'; END IF;
  IF (SELECT has_function_privilege('ui47_app','b2b_lock.lock_oidc_transaction_v1(text,text,text,text,timestamp with time zone)','EXECUTE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_oidc_transaction_v1(text,text,text,text,timestamp with time zone) execute'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_proc p CROSS JOIN LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) x
            WHERE p.oid=to_regprocedure('b2b_lock.lock_oidc_transaction_v1(text,text,text,text,timestamp with time zone)') AND NOT (
              (x.grantee='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE') OR
              (x.grantee='ui47_migrator'::regrole AND x.grantor='ui47_b2b_lock_owner'::regrole AND x.privilege_type='EXECUTE' AND x.is_grantable) OR
              (x.grantee='ui47_app'::regrole AND x.grantor='ui47_migrator'::regrole AND x.privilege_type='EXECUTE' AND NOT x.is_grantable))) IS DISTINCT FROM 0 THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_oidc_transaction_v1(text,text,text,text,timestamp with time zone) ACL'; END IF;
  IF (SELECT has_function_privilege('ui47_migrator','b2b_lock.lock_oidc_transaction_v1(text,text,text,text,timestamp with time zone)','EXECUTE WITH GRANT OPTION')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock.lock_oidc_transaction_v1(text,text,text,text,timestamp with time zone) migrator delegation'; END IF;
  IF (SELECT has_schema_privilege('ui47_b2b_lock_owner','public','USAGE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: public owner usage'; END IF;
  IF (SELECT has_schema_privilege('ui47_b2b_lock_owner','public','CREATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: public owner create'; END IF;
  IF (SELECT has_schema_privilege('ui47_b2b_lock_owner','b2b_lock','USAGE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock owner usage'; END IF;
  IF (SELECT has_schema_privilege('ui47_b2b_lock_owner','b2b_lock','CREATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: b2b_lock owner create'; END IF;
  IF (SELECT has_database_privilege('ui47_b2b_lock_owner',current_database(),'CREATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: owner database CREATE'; END IF;
  IF (SELECT has_database_privilege('ui47_b2b_lock_owner',current_database(),'TEMP')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: owner database TEMP'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.local_users','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner table SELECT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.local_users','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner table INSERT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.local_users','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner table UPDATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.local_users','DELETE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner table DELETE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.local_users','TRUNCATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner table TRUNCATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.local_users','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner table REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.local_users','TRIGGER')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner table TRIGGER'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.local_users','MAINTAIN')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner table MAINTAIN'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','id','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner column id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner delegation id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner column id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner delegation id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','id','UPDATE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner column id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner delegation id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner column id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner delegation id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','state','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner column state SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','state','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner delegation state SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','state','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner column state INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','state','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner delegation state INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','state','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner column state UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','state','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner delegation state UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','state','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner column state REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.local_users','state','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: local_users owner delegation state REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.external_identities','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner table SELECT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.external_identities','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner table INSERT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.external_identities','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner table UPDATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.external_identities','DELETE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner table DELETE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.external_identities','TRUNCATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner table TRUNCATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.external_identities','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner table REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.external_identities','TRIGGER')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner table TRIGGER'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.external_identities','MAINTAIN')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner table MAINTAIN'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','id','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','id','UPDATE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','user_id','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column user_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','user_id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation user_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','user_id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column user_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','user_id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation user_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','user_id','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column user_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','user_id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation user_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','user_id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column user_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','user_id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation user_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','issuer','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column issuer SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','issuer','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation issuer SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','issuer','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column issuer INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','issuer','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation issuer INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','issuer','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column issuer UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','issuer','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation issuer UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','issuer','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column issuer REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','issuer','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation issuer REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','subject','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column subject SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','subject','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation subject SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','subject','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column subject INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','subject','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation subject INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','subject','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column subject UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','subject','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation subject UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','subject','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner column subject REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.external_identities','subject','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: external_identities owner delegation subject REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.company_memberships','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner table SELECT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.company_memberships','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner table INSERT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.company_memberships','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner table UPDATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.company_memberships','DELETE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner table DELETE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.company_memberships','TRUNCATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner table TRUNCATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.company_memberships','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner table REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.company_memberships','TRIGGER')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner table TRIGGER'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.company_memberships','MAINTAIN')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner table MAINTAIN'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','id','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','id','UPDATE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','user_id','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column user_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','user_id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation user_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','user_id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column user_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','user_id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation user_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','user_id','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column user_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','user_id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation user_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','user_id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column user_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','user_id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation user_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','company_id','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column company_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','company_id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation company_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','company_id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column company_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','company_id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation company_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','company_id','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column company_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','company_id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation company_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','company_id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column company_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','company_id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation company_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','state','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column state SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','state','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation state SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','state','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column state INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','state','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation state INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','state','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column state UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','state','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation state UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','state','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column state REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','state','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation state REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','role','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column role SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','role','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation role SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','role','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column role INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','role','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation role INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','role','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column role UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','role','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation role UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','role','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner column role REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.company_memberships','role','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: company_memberships owner delegation role REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.membership_permissions','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner table SELECT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.membership_permissions','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner table INSERT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.membership_permissions','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner table UPDATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.membership_permissions','DELETE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner table DELETE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.membership_permissions','TRUNCATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner table TRUNCATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.membership_permissions','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner table REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.membership_permissions','TRIGGER')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner table TRIGGER'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.membership_permissions','MAINTAIN')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner table MAINTAIN'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','membership_id','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column membership_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','membership_id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation membership_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','membership_id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column membership_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','membership_id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation membership_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','membership_id','UPDATE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column membership_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','membership_id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation membership_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','membership_id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column membership_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','membership_id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation membership_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','permission','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column permission SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','permission','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation permission SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','permission','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column permission INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','permission','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation permission INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','permission','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column permission UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','permission','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation permission UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','permission','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column permission REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','permission','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation permission REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','role','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column role SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','role','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation role SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','role','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column role INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','role','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation role INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','role','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column role UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','role','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation role UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','role','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner column role REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.membership_permissions','role','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: membership_permissions owner delegation role REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.application_sessions','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner table SELECT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.application_sessions','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner table INSERT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.application_sessions','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner table UPDATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.application_sessions','DELETE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner table DELETE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.application_sessions','TRUNCATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner table TRUNCATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.application_sessions','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner table REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.application_sessions','TRIGGER')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner table TRIGGER'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.application_sessions','MAINTAIN')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner table MAINTAIN'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','secret_digest','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column secret_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','secret_digest','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation secret_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','secret_digest','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column secret_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','secret_digest','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation secret_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','secret_digest','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column secret_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','secret_digest','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation secret_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','secret_digest','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column secret_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','secret_digest','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation secret_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','csrf_digest','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column csrf_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','csrf_digest','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation csrf_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','csrf_digest','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column csrf_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','csrf_digest','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation csrf_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','csrf_digest','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column csrf_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','csrf_digest','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation csrf_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','csrf_digest','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column csrf_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','csrf_digest','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation csrf_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','user_id','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column user_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','user_id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation user_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','user_id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column user_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','user_id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation user_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','user_id','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column user_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','user_id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation user_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','user_id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column user_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','user_id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation user_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','external_identity_id','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column external_identity_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','external_identity_id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation external_identity_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','external_identity_id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column external_identity_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','external_identity_id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation external_identity_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','external_identity_id','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column external_identity_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','external_identity_id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation external_identity_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','external_identity_id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column external_identity_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','external_identity_id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation external_identity_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','authenticated_at','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column authenticated_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','authenticated_at','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation authenticated_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','authenticated_at','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column authenticated_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','authenticated_at','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation authenticated_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','authenticated_at','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column authenticated_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','authenticated_at','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation authenticated_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','authenticated_at','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column authenticated_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','authenticated_at','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation authenticated_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','created_at','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column created_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','created_at','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation created_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','created_at','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column created_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','created_at','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation created_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','created_at','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column created_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','created_at','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation created_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','created_at','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column created_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','created_at','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation created_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','last_activity_at','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column last_activity_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','last_activity_at','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation last_activity_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','last_activity_at','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column last_activity_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','last_activity_at','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation last_activity_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','last_activity_at','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column last_activity_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','last_activity_at','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation last_activity_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','last_activity_at','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column last_activity_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','last_activity_at','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation last_activity_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_expires_at','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column absolute_expires_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_expires_at','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation absolute_expires_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_expires_at','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column absolute_expires_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_expires_at','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation absolute_expires_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_expires_at','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column absolute_expires_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_expires_at','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation absolute_expires_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_expires_at','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column absolute_expires_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_expires_at','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation absolute_expires_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','idle_timeout_seconds','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column idle_timeout_seconds SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','idle_timeout_seconds','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation idle_timeout_seconds SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','idle_timeout_seconds','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column idle_timeout_seconds INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','idle_timeout_seconds','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation idle_timeout_seconds INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','idle_timeout_seconds','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column idle_timeout_seconds UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','idle_timeout_seconds','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation idle_timeout_seconds UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','idle_timeout_seconds','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column idle_timeout_seconds REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','idle_timeout_seconds','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation idle_timeout_seconds REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_timeout_seconds','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column absolute_timeout_seconds SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_timeout_seconds','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation absolute_timeout_seconds SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_timeout_seconds','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column absolute_timeout_seconds INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_timeout_seconds','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation absolute_timeout_seconds INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_timeout_seconds','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column absolute_timeout_seconds UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_timeout_seconds','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation absolute_timeout_seconds UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_timeout_seconds','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column absolute_timeout_seconds REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','absolute_timeout_seconds','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation absolute_timeout_seconds REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','revoked_at','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column revoked_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','revoked_at','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation revoked_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','revoked_at','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column revoked_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','revoked_at','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation revoked_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','revoked_at','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column revoked_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','revoked_at','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation revoked_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','revoked_at','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column revoked_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','revoked_at','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation revoked_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','replaced_by','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column replaced_by SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','replaced_by','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation replaced_by SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','replaced_by','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column replaced_by INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','replaced_by','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation replaced_by INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','replaced_by','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column replaced_by UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','replaced_by','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation replaced_by UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','replaced_by','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column replaced_by REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','replaced_by','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation replaced_by REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','contract_version','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column contract_version SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','contract_version','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation contract_version SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','contract_version','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column contract_version INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','contract_version','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation contract_version INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','contract_version','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column contract_version UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','contract_version','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation contract_version UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','contract_version','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner column contract_version REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.application_sessions','contract_version','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: application_sessions owner delegation contract_version REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.oidc_transactions','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner table SELECT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.oidc_transactions','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner table INSERT'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.oidc_transactions','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner table UPDATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.oidc_transactions','DELETE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner table DELETE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.oidc_transactions','TRUNCATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner table TRUNCATE'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.oidc_transactions','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner table REFERENCES'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.oidc_transactions','TRIGGER')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner table TRIGGER'; END IF;
  IF (SELECT has_table_privilege('ui47_b2b_lock_owner','public.oidc_transactions','MAINTAIN')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner table MAINTAIN'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','transaction_id','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column transaction_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','transaction_id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation transaction_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','transaction_id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column transaction_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','transaction_id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation transaction_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','transaction_id','UPDATE')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column transaction_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','transaction_id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation transaction_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','transaction_id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column transaction_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','transaction_id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation transaction_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','state_digest','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column state_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','state_digest','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation state_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','state_digest','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column state_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','state_digest','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation state_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','state_digest','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column state_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','state_digest','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation state_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','state_digest','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column state_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','state_digest','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation state_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','browser_binding_digest','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column browser_binding_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','browser_binding_digest','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation browser_binding_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','browser_binding_digest','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column browser_binding_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','browser_binding_digest','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation browser_binding_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','browser_binding_digest','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column browser_binding_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','browser_binding_digest','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation browser_binding_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','browser_binding_digest','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column browser_binding_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','browser_binding_digest','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation browser_binding_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','policy_digest','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column policy_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','policy_digest','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation policy_digest SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','policy_digest','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column policy_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','policy_digest','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation policy_digest INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','policy_digest','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column policy_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','policy_digest','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation policy_digest UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','policy_digest','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column policy_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','policy_digest','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation policy_digest REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','nonce','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column nonce SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','nonce','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation nonce SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','nonce','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column nonce INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','nonce','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation nonce INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','nonce','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column nonce UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','nonce','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation nonce UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','nonce','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column nonce REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','nonce','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation nonce REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','code_verifier','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column code_verifier SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','code_verifier','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation code_verifier SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','code_verifier','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column code_verifier INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','code_verifier','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation code_verifier INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','code_verifier','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column code_verifier UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','code_verifier','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation code_verifier UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','code_verifier','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column code_verifier REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','code_verifier','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation code_verifier REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','issuer','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column issuer SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','issuer','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation issuer SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','issuer','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column issuer INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','issuer','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation issuer INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','issuer','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column issuer UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','issuer','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation issuer UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','issuer','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column issuer REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','issuer','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation issuer REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','client_id','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column client_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','client_id','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation client_id SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','client_id','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column client_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','client_id','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation client_id INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','client_id','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column client_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','client_id','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation client_id UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','client_id','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column client_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','client_id','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation client_id REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','callback_url','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column callback_url SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','callback_url','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation callback_url SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','callback_url','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column callback_url INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','callback_url','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation callback_url INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','callback_url','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column callback_url UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','callback_url','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation callback_url UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','callback_url','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column callback_url REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','callback_url','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation callback_url REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','return_target','SELECT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column return_target SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','return_target','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation return_target SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','return_target','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column return_target INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','return_target','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation return_target INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','return_target','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column return_target UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','return_target','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation return_target UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','return_target','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column return_target REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','return_target','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation return_target REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','created_at','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column created_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','created_at','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation created_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','created_at','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column created_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','created_at','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation created_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','created_at','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column created_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','created_at','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation created_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','created_at','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column created_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','created_at','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation created_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','expires_at','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column expires_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','expires_at','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation expires_at SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','expires_at','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column expires_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','expires_at','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation expires_at INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','expires_at','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column expires_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','expires_at','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation expires_at UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','expires_at','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column expires_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','expires_at','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation expires_at REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','contract_version','SELECT')) IS DISTINCT FROM true THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column contract_version SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','contract_version','SELECT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation contract_version SELECT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','contract_version','INSERT')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column contract_version INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','contract_version','INSERT WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation contract_version INSERT'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','contract_version','UPDATE')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column contract_version UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','contract_version','UPDATE WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation contract_version UPDATE'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','contract_version','REFERENCES')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner column contract_version REFERENCES'; END IF;
  IF (SELECT has_column_privilege('ui47_b2b_lock_owner','public.oidc_transactions','contract_version','REFERENCES WITH GRANT OPTION')) IS DISTINCT FROM false THEN RAISE EXCEPTION 'B2B lock contract mismatch: oidc_transactions owner delegation contract_version REFERENCES'; END IF;
  IF (SELECT count(*) FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind IN ('r','p','S') AND c.relname NOT IN ('local_users','external_identities','company_memberships','membership_permissions','application_sessions','oidc_transactions')
        AND CASE WHEN c.relkind='S' THEN has_sequence_privilege('ui47_b2b_lock_owner',c.oid,'USAGE,SELECT,UPDATE')
          ELSE has_table_privilege('ui47_b2b_lock_owner',c.oid,'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER,MAINTAIN')
            OR has_any_column_privilege('ui47_b2b_lock_owner',c.oid,'SELECT,INSERT,UPDATE,REFERENCES') END) IS DISTINCT FROM 0 THEN RAISE EXCEPTION 'B2B lock contract mismatch: owner other tables'; END IF;
END; $locks$;

CREATE TABLE public.local_credentials (
    user_id integer PRIMARY KEY REFERENCES public.local_users(id) ON DELETE RESTRICT,
    credential_id uuid NOT NULL UNIQUE,
    external_identity_id integer NOT NULL UNIQUE,
    email varchar(254) NOT NULL UNIQUE,
    password_hash varchar(512) NOT NULL,
    CONSTRAINT fk_local_credentials_identity FOREIGN KEY (external_identity_id, user_id)
        REFERENCES public.external_identities(id, user_id) ON DELETE RESTRICT,
    CONSTRAINT ck_local_credentials_email CHECK (email = lower(trim(email)) AND length(email) BETWEEN 3 AND 254),
    CONSTRAINT ck_local_credentials_hash CHECK (password_hash LIKE '$argon2id$%' AND length(password_hash) <= 512)
);
CREATE TABLE public.local_login_buckets (
    bucket varchar(64) PRIMARY KEY,
    window_started timestamptz NOT NULL,
    attempts integer NOT NULL CHECK (attempts > 0)
);
CREATE INDEX ix_local_login_buckets_window_started ON public.local_login_buckets(window_started);
REVOKE ALL ON public.local_credentials, public.local_login_buckets FROM PUBLIC;
-- No role names or automatic GRANT: approve the existing runtime role explicitly.
-- Required: SELECT only on credentials; SELECT/INSERT/UPDATE/DELETE on buckets.
-- No credential INSERT/UPDATE/DELETE, identity creation or membership grants
-- are needed by the login runtime. Provisioning uses a separate admin authority.

GRANT SELECT (user_id, credential_id, external_identity_id, email, password_hash) ON TABLE public.local_credentials TO ui47_app;
GRANT DELETE ON TABLE public.local_login_buckets TO ui47_app;
GRANT SELECT (bucket, window_started, attempts) ON TABLE public.local_login_buckets TO ui47_app;
GRANT INSERT (bucket, window_started, attempts) ON TABLE public.local_login_buckets TO ui47_app;
GRANT UPDATE (window_started, attempts) ON TABLE public.local_login_buckets TO ui47_app;
DO $local_acl$ BEGIN
IF EXISTS (SELECT 1 FROM (
            SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_class c
              CROSS JOIN LATERAL aclexplode(c.relacl) x WHERE c.oid='public.local_credentials'::regclass
            UNION ALL SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_attribute a
              CROSS JOIN LATERAL aclexplode(a.attacl) x WHERE a.attrelid='public.local_credentials'::regclass AND a.attnum>0
            ) grants WHERE grantee=0 OR (grantee='ui47_app'::regrole
              AND (is_grantable OR grantor<>'ui47_migrator'::regrole)))
          THEN RAISE EXCEPTION 'LOCAL_AUTH_UNSAFE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_credentials','SELECT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_credentials','INSERT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_credentials','UPDATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_credentials','DELETE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_credentials','TRUNCATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_credentials','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_credentials','TRIGGER') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_credentials','MAINTAIN') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','user_id','SELECT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','user_id','INSERT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','user_id','UPDATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','user_id','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','credential_id','SELECT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','credential_id','INSERT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','credential_id','UPDATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','credential_id','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','external_identity_id','SELECT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','external_identity_id','INSERT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','external_identity_id','UPDATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','external_identity_id','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','email','SELECT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','email','INSERT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','email','UPDATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','email','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','password_hash','SELECT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','password_hash','INSERT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','password_hash','UPDATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_credentials','password_hash','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF EXISTS (SELECT 1 FROM (
            SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_class c
              CROSS JOIN LATERAL aclexplode(c.relacl) x WHERE c.oid='public.local_login_buckets'::regclass
            UNION ALL SELECT x.grantee,x.grantor,x.is_grantable FROM pg_catalog.pg_attribute a
              CROSS JOIN LATERAL aclexplode(a.attacl) x WHERE a.attrelid='public.local_login_buckets'::regclass AND a.attnum>0
            ) grants WHERE grantee=0 OR (grantee='ui47_app'::regrole
              AND (is_grantable OR grantor<>'ui47_migrator'::regrole)))
          THEN RAISE EXCEPTION 'LOCAL_AUTH_UNSAFE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_login_buckets','SELECT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_login_buckets','INSERT') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_login_buckets','UPDATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_login_buckets','DELETE') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_login_buckets','TRUNCATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_login_buckets','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_login_buckets','TRIGGER') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_table_privilege('ui47_app','public.local_login_buckets','MAINTAIN') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_TABLE_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','bucket','SELECT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','bucket','INSERT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','bucket','UPDATE') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','bucket','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','window_started','SELECT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','window_started','INSERT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','window_started','UPDATE') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','window_started','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','attempts','SELECT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','attempts','INSERT') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','attempts','UPDATE') IS DISTINCT FROM true THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
IF has_column_privilege('ui47_app','public.local_login_buckets','attempts','REFERENCES') IS DISTINCT FROM false THEN RAISE EXCEPTION 'LOCAL_AUTH_COLUMN_ACL'; END IF;
END; $local_acl$;
ROLLBACK;
