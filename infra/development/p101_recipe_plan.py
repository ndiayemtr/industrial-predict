"""Offline rendering only. No database driver, subprocess, engine or execution.

SQL files deliberately end in ROLLBACK. A separately authorized operator must
review the identity, backup and postconditions before choosing to commit.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import argparse
from app.services.p101_recipe_provenance import row_digest


def recipe():
    start = datetime(2026, 11, 1, 8, tzinfo=timezone.utc)
    rows = []
    for i, value in enumerate((40, 41, 39, 42, 38, 40, 41, 39, 42, 38, 65)):
        row = dict(sensor_id=5, timestamp=(start+timedelta(days=i)).isoformat(timespec='microseconds'),
                   value=value, quality='good')
        rows.append({**row, 'sha256': row_digest(row)})
    return dict(schema='p101-synthetic-recipe-v1', source_id='p101-dev-recipe-thermal-20261202', synthetic=True,
                scope=dict(company_id=2, site_id=3, equipment_id=4, sensor_id=5),
                sensor_type='temperature', unit='°C', rows=rows)


GUARD = """BEGIN;
SET LOCAL lock_timeout='5s';
SET LOCAL statement_timeout='30s';
DO $guard$ BEGIN
 IF current_database()<>'industrial_predict_dev' OR current_user<>'ui47_migrator'
 OR (SELECT oid FROM pg_database WHERE datname=current_database())<>16384
 OR current_setting('app.development_instance_id',true) IS DISTINCT FROM 'fb3284bd-fb7b-4c22-b620-96a1564b1d0c'
 OR (SELECT system_identifier::text FROM pg_catalog.pg_control_system())<>'7697614558579179559'
 OR (SELECT ssl FROM pg_catalog.pg_stat_ssl WHERE pid=pg_backend_pid()) IS DISTINCT FROM true
 OR (SELECT version_num FROM public.alembic_version) IS DISTINCT FROM 'rbac_042_permissions'
 THEN RAISE EXCEPTION 'P101_DESTINATION_REFUSED'; END IF;
END $guard$;
"""


def import_sql():
    payload = json.dumps(recipe()['rows'], separators=(',', ':'))
    return GUARD + """-- Only 11 synthetic observations for company2/site3/equipment4/sensor5.
-- Explicit short table lock prevents phantom inserts in the reviewed window.
LOCK TABLE public.measurements IN SHARE ROW EXCLUSIVE MODE;
DO $import$ DECLARE r record; actual_count integer; BEGIN
 IF NOT EXISTS(SELECT 1 FROM public.sensors n JOIN public.equipments e ON e.id=n.equipment_id
 JOIN public.sites s ON s.id=e.site_id WHERE n.id=5 AND e.id=4 AND s.id=3 AND s.company_id=2
 AND n.sensor_type='temperature' AND n.unit='°C') THEN RAISE EXCEPTION 'P101_SCOPE_REFUSED'; END IF;
 FOR r IN SELECT * FROM jsonb_to_recordset($rows$""" + payload + """$rows$::jsonb)
 AS x(sensor_id integer,timestamp timestamptz,value double precision,quality text,sha256 text) LOOP
 SELECT count(*) INTO actual_count FROM public.measurements WHERE sensor_id=5 AND timestamp=r.timestamp;
 IF actual_count=0 THEN
  INSERT INTO public.measurements(sensor_id,timestamp,value,quality) VALUES(5,r.timestamp,r.value,r.quality);
 ELSIF actual_count<>1 OR NOT EXISTS(SELECT 1 FROM public.measurements WHERE sensor_id=5
  AND timestamp=r.timestamp AND value=r.value AND quality=r.quality) THEN
  RAISE EXCEPTION 'P101_EXISTING_ROW_CONFLICT';
 END IF;
 END LOOP;
 IF (SELECT count(*) FROM public.measurements WHERE sensor_id=5 AND timestamp BETWEEN
 '2026-11-01T08:00:00Z'::timestamptz AND '2026-11-11T08:00:00Z'::timestamptz)<>11
 THEN RAISE EXCEPTION 'P101_WINDOW_CONFLICT'; END IF;
END $import$;
SELECT id,sensor_id,timestamp,value,quality FROM public.measurements WHERE sensor_id=5
 AND timestamp BETWEEN '2026-11-01T08:00:00Z'::timestamptz AND '2026-11-11T08:00:00Z'::timestamptz ORDER BY timestamp,id;
-- Review-only default; COMMIT requires separate explicit approval and verified postconditions.
ROLLBACK;
"""


def permissions_sql():
    return GUARD + """-- Administrative migrator operation, never self-delegation through the API.
LOCK TABLE public.membership_permissions IN SHARE ROW EXCLUSIVE MODE;
DO $rights$ DECLARE baseline text[]; added_count integer; BEGIN
 PERFORM id FROM public.local_users WHERE id=1 AND state='active' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'P101_ACCOUNT_REFUSED'; END IF;
 PERFORM id FROM public.company_memberships WHERE id=1 AND user_id=1 AND company_id=2
 AND role='company_admin' AND state='active' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'P101_ADMIN_REFUSED'; END IF;
 SELECT array_agg(permission ORDER BY permission) INTO baseline FROM public.membership_permissions
 WHERE membership_id=1 AND permission NOT IN ('predictions:read','predictions:analyze');
 IF baseline IS DISTINCT FROM ARRAY['assets:read','companies:read','companies:update',
 'measurements:read','memberships:manage','permissions:manage']::text[]
 THEN RAISE EXCEPTION 'P101_BASELINE_CHANGED'; END IF;
 IF EXISTS(SELECT 1 FROM public.membership_permissions WHERE membership_id=1 AND role<>'company_admin')
 THEN RAISE EXCEPTION 'P101_ROLE_MISMATCH'; END IF;
 INSERT INTO public.membership_permissions(membership_id,permission,role)
 SELECT 1,p,'company_admin' FROM unnest(ARRAY['predictions:read','predictions:analyze']) p
 WHERE NOT EXISTS(SELECT 1 FROM public.membership_permissions WHERE membership_id=1 AND permission=p);
 GET DIAGNOSTICS added_count=ROW_COUNT;
 IF added_count>0 THEN
  UPDATE public.application_sessions SET revoked_at=clock_timestamp() WHERE user_id=1 AND revoked_at IS NULL;
 END IF;
 IF (SELECT count(*) FROM public.membership_permissions WHERE membership_id=1)<>8
 THEN RAISE EXCEPTION 'P101_GRANTS_POSTCONDITION'; END IF;
END $rights$;
SELECT permission,role FROM public.membership_permissions WHERE membership_id=1 ORDER BY permission;
SELECT count(*) AS unrevoked FROM public.application_sessions WHERE user_id=1 AND revoked_at IS NULL;
-- Export the operator approval, before/after grants and revocation count to the private activation record.
ROLLBACK;
"""


def render(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    files = {'recipe-manifest.json': json.dumps(recipe(), ensure_ascii=False, indent=2)+'\n',
             'import-review.sql': import_sql(), 'permissions-review.sql': permissions_sql(),
             'activation-review.sql': import_sql().removesuffix('ROLLBACK;\n') + permissions_sql().removeprefix(GUARD)}
    for name, value in files.items():
        path = directory/name
        data = value.encode('utf-8')
        if path.exists() and path.read_bytes() != data:
            raise ValueError('P101_PLAN_FILE_CONFLICT')
        path.write_bytes(data)
    return {name: hashlib.sha256(value.encode('utf-8')).hexdigest() for name,value in files.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    print(json.dumps(render(parser.parse_args().output_dir), indent=2))
