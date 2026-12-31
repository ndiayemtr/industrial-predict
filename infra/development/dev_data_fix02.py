"""Explicit additive FIX-02 installation on the one already populated daily DEV."""
from pathlib import Path
import json
import sys
from sqlalchemy import text

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'infra/development')]
import manage,auth_mvp,dev_runtime
from dev_data import fingerprint,preserved


def apply(config):
    manage.verify_container(config);manage.verify_volume(config)
    assert config['mode']=='local-development'
    assert dev_runtime.published()['name']=='main-SFCVEQZI.js'
    engine=auth_mvp.engine(config,'migrator')
    try:
        with engine.begin() as c:
            auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
            c.exec_driver_sql("SET LOCAL lock_timeout='5s'")
            c.exec_driver_sql("SET LOCAL statement_timeout='30s'")
            c.exec_driver_sql('SELECT pg_advisory_xact_lock(170201,2)')
            before=fingerprint(c)
            assert len(before['sensors'])==17 and len(before['measurements'])==153
            # No automatic retry after an uncertain installation outcome.
            assert c.execute(text("SELECT to_regclass('public.maintenance_assignments')")).scalar_one() is None
            c.exec_driver_sql((ROOT/'backend/r102_migrations/dev_data_01_fix_02.sql').read_text(encoding='utf-8'),execution_options={'no_parameters':True})
            for company,user,email in ((1,17,'devdata01.admin.1@industrial-predict.test'),(2,21,'devdata01.admin.2@industrial-predict.test')):
                member=c.execute(text('''SELECT m.id FROM public.company_memberships m JOIN public.local_users u ON u.id=m.user_id
                    JOIN public.local_credentials l ON l.user_id=u.id
                    WHERE m.user_id=:u AND m.company_id=:c AND m.role='company_admin' AND m.state='active' AND u.state='active'
                    AND l.email=:email FOR UPDATE OF m,u'''),dict(u=user,c=company,email=email)).scalar_one()
                c.execute(text("INSERT INTO public.membership_permissions(membership_id,permission,role) VALUES (:m,'maintenance:assign','company_admin')"),dict(m=member))
                # Explicit permission changes invalidate existing sessions, preserving the existing revocation contract.
                c.execute(text('UPDATE public.application_sessions SET revoked_at=clock_timestamp() WHERE user_id=:u AND revoked_at IS NULL'),dict(u=user))
            preserved(before,fingerprint(c))
            result=dict(installed=True,explicit_grants=2,sensors=17,measurements=153,business_rows_preserved=True)
        return result
    finally:engine.dispose()


if __name__=='__main__':
    if sys.argv[1:]!=['--apply-dev-data-01-fix-02']:raise SystemExit('EXPLICIT_FIX02_REQUIRED')
    print(json.dumps(apply(manage.load_config('D:/integration/industrial-predict/development/config.json'))))
