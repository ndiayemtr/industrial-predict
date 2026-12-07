BEGIN;
SET LOCAL lock_timeout='5s';
SET LOCAL statement_timeout='30s';
DO $guard$ BEGIN
 IF current_database()<>'industrial_predict_dev' OR current_user<>'ui47_migrator'
 OR (SELECT oid FROM pg_database WHERE datname=current_database())<>16384
 OR current_setting('app.development_instance_id',true) IS DISTINCT FROM 'fb3284bd-fb7b-4c22-b620-96a1564b1d0c'
 OR (SELECT system_identifier::text FROM pg_catalog.pg_control_system())<>'7697614558579179559'
 OR (SELECT ssl FROM pg_catalog.pg_stat_ssl WHERE pid=pg_backend_pid()) IS DISTINCT FROM true
 OR (SELECT version_num FROM public.alembic_version) IS DISTINCT FROM 'rbac_042_permissions'
 OR (SELECT version_num FROM public.platform_alembic_version) IS DISTINCT FROM 'admin_0001'
 OR (SELECT version_num FROM public.r102_alembic_version) IS DISTINCT FROM 'r102_0003_decisions'
 THEN RAISE EXCEPTION 'P101_DESTINATION_REFUSED'; END IF;
END $guard$;
-- SYNTHETIC CASE 02 ONLY. No permissions, old measurements or R102 rows are changed.
-- This file is REVIEW ONLY and deliberately ends in ROLLBACK.
LOCK TABLE public.measurements IN SHARE ROW EXCLUSIVE MODE;
DO $case02$
DECLARE before_record jsonb; before_tracking jsonb; before_events jsonb;
BEGIN
 IF NOT EXISTS(SELECT 1 FROM public.sensors n JOIN public.equipments e ON e.id=n.equipment_id
 JOIN public.sites s ON s.id=e.site_id WHERE n.id=5 AND e.id=4 AND s.id=3 AND s.company_id=2
 AND n.sensor_type='temperature' AND n.unit='°C') THEN RAISE EXCEPTION 'P101_SCOPE_REFUSED'; END IF;
 IF NOT EXISTS(SELECT 1 FROM public.r102_recommendation_tracking WHERE recommendation_id=1
 AND status='REJECTED' AND version=2 AND owner_user_id=1)
 OR (SELECT count(*) FROM public.r102_recommendation_events WHERE recommendation_id=1)<>2
 THEN RAISE EXCEPTION 'R102_RECORD1_STATE_CHANGED'; END IF;
 SELECT to_jsonb(r) INTO STRICT before_record FROM public.r102_recommendations r WHERE id=1;
 SELECT to_jsonb(t) INTO STRICT before_tracking FROM public.r102_recommendation_tracking t WHERE recommendation_id=1;
 SELECT jsonb_agg(to_jsonb(e) ORDER BY e.version,e.id) INTO before_events FROM public.r102_recommendation_events e WHERE recommendation_id=1;
 IF EXISTS(SELECT 1 FROM public.measurements WHERE sensor_id=5 AND timestamp BETWEEN
 '2026-11-21T08:00:00Z'::timestamptz AND '2026-12-01T08:00:00Z'::timestamptz)
 THEN RAISE EXCEPTION 'P101_CASE02_WINDOW_NOT_EMPTY'; END IF;
 INSERT INTO public.measurements(sensor_id,timestamp,value,quality)
 SELECT sensor_id,timestamp,value,quality FROM jsonb_to_recordset($rows$[{"sensor_id":5,"timestamp":"2026-11-21T08:00:00.000000+00:00","value":40,"quality":"good","sha256":"c33967f6ffe3a71c518c1551aff8c94f36b81d84ded32d121f0fa1e16c51f01b"},{"sensor_id":5,"timestamp":"2026-11-22T08:00:00.000000+00:00","value":41,"quality":"good","sha256":"74f9c4cb389b28a35b86a2abaf21a6530fb5b9225b73b148a4eb9f141102b0ba"},{"sensor_id":5,"timestamp":"2026-11-23T08:00:00.000000+00:00","value":39,"quality":"good","sha256":"9ce78601f252e96e28e15388af495e99af53d01883a84c68cd284d3b767c1445"},{"sensor_id":5,"timestamp":"2026-11-24T08:00:00.000000+00:00","value":42,"quality":"good","sha256":"a0a90a0bfbee4c732fc5854e4a61979a916fdd5da71fe2c2b1ddf6733a6eb691"},{"sensor_id":5,"timestamp":"2026-11-25T08:00:00.000000+00:00","value":38,"quality":"good","sha256":"28c9214fe7c65682714098b142e5d915f4eac643b01100294392f97c4d4534a9"},{"sensor_id":5,"timestamp":"2026-11-26T08:00:00.000000+00:00","value":40,"quality":"good","sha256":"3b761b613c9f87bc2a4b6c3c26a69b2d4f05c89c83a329c184b6fa410237ccc0"},{"sensor_id":5,"timestamp":"2026-11-27T08:00:00.000000+00:00","value":41,"quality":"good","sha256":"c5abedac9c489df163d2ba3925c188f292224a915d0b9bf6fada70c373ac0673"},{"sensor_id":5,"timestamp":"2026-11-28T08:00:00.000000+00:00","value":39,"quality":"good","sha256":"8851de9a0c4f2959dcc49fdbc9efb0958e9fb3a92bb98d6ed6589aeb54280dd1"},{"sensor_id":5,"timestamp":"2026-11-29T08:00:00.000000+00:00","value":42,"quality":"good","sha256":"fcbd194965477d2fff0e9bf655eab05b11c3c4317d1ab13447be64241ba46fd1"},{"sensor_id":5,"timestamp":"2026-11-30T08:00:00.000000+00:00","value":38,"quality":"good","sha256":"d156dcaa8aa5350e671d4ab4a69dd0f28bf4e594f2fdd4e26fe73b8edd99552b"},{"sensor_id":5,"timestamp":"2026-12-01T08:00:00.000000+00:00","value":65,"quality":"good","sha256":"737d2dddfd0e7fc21e8289d7368d87e15f780e2a38739fe71a82d1fb1e6699f6"}]$rows$::jsonb)
 AS x(sensor_id integer,timestamp timestamptz,value double precision,quality text,sha256 text)
 ORDER BY timestamp;
 IF (SELECT count(*) FROM public.measurements WHERE sensor_id=5 AND timestamp BETWEEN
 '2026-11-21T08:00:00Z'::timestamptz AND '2026-12-01T08:00:00Z'::timestamptz)<>11
 THEN RAISE EXCEPTION 'P101_CASE02_WINDOW_COUNT'; END IF;
 IF before_record IS DISTINCT FROM (SELECT to_jsonb(r) FROM public.r102_recommendations r WHERE id=1)
 OR before_tracking IS DISTINCT FROM (SELECT to_jsonb(t) FROM public.r102_recommendation_tracking t WHERE recommendation_id=1)
 OR before_events IS DISTINCT FROM (SELECT jsonb_agg(to_jsonb(e) ORDER BY e.version,e.id) FROM public.r102_recommendation_events e WHERE recommendation_id=1)
 THEN RAISE EXCEPTION 'R102_RECORD1_CHANGED'; END IF;
END $case02$;
SELECT id,sensor_id,timestamp,value,quality FROM public.measurements WHERE sensor_id=5 AND timestamp BETWEEN
 '2026-11-21T08:00:00Z'::timestamptz AND '2026-12-01T08:00:00Z'::timestamptz ORDER BY timestamp,id;
-- COMMIT requires separate explicit human authorization, fresh backup and verified row digests.
ROLLBACK;
