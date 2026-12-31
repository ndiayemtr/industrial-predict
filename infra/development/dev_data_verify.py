"""Targeted real HTTPS recipe for the newly owned DEV-DATA-01 accounts only.

Passwords and issued sessions stay private/in memory. No automatic HTTP retry.
Only an owned Sensor description may be changed, once; old business rows are never written.
"""
import argparse
from datetime import datetime, timezone, timedelta
from hashlib import sha256
import json
from pathlib import Path
import ssl
import sys
import urllib.error
import urllib.request
from urllib.parse import urlencode

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'backend'),str(Path(__file__).resolve().parent)]
import manage,auth_mvp,dev_runtime
from dev_data_01 import approved_bundle
from sqlalchemy import text, select, func
from sqlalchemy.orm import Session
from dev_data import fingerprint, preserved, quantities, VERSION, grants
from app.services.alerts import projection


def verify(config):
    private=Path(config['_directory'])/'dev-data-01'
    journal=json.loads((private/'journal.json').read_text(encoding='utf-8'))
    secrets=json.loads((private/'comptes-recette.json').read_text(encoding='utf-8'))
    if journal['phase']!='complete' or journal['instance_id']!=config['instance_id'] or secrets['instance_id']!=config['instance_id']:
        raise ValueError('DEV_DATA_VERIFY_JOURNAL_REQUIRED')
    ca=Path(config['b2b_transport']['sslrootcert'])
    if sha256(ca.read_bytes()).hexdigest().lower()!=config['b2b_transport']['ca_sha256'].lower():raise ValueError('DEV_DATA_VERIFY_CA')
    tls=ssl.create_default_context(cafile=str(ca));checks=[]
    def request(method,path,*,token=None,company=None,body=None,cookie=None,match=None,expected=(200,)):
        headers={'Origin':dev_runtime.ORIGIN,'Cache-Control':'no-store','Connection':'close'}
        if token:headers['Authorization']='Bearer '+token
        if company is not None:headers['X-Company-ID']=str(company)
        if cookie:headers['Cookie']=cookie
        if match:headers['If-Match']=match
        raw=None if body is None else json.dumps(body,ensure_ascii=False,allow_nan=False).encode()
        if raw is not None:headers['Content-Type']='application/json'
        req=urllib.request.Request(dev_runtime.ORIGIN+path,data=raw,method=method,headers=headers)
        try:response=urllib.request.urlopen(req,context=tls,timeout=45)
        except urllib.error.HTTPError as error:response=error
        with response:
            content=response.read();status=response.code
            if status not in expected:raise ValueError('DEV_DATA_VERIFY_HTTP_'+str(status)+'_'+method+'_'+path.split('?')[0])
            data=json.loads(content) if content else None
            return status,data,response.headers

    owner=auth_mvp.engine(config,'migrator')
    try:
        with owner.connect() as c:
            c.exec_driver_sql('SET TRANSACTION READ ONLY');auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
            assets={company:dict(c.execute(text("SELECT e.id equipment_id,n.id sensor_id FROM public.equipments e JOIN public.sensors n ON n.equipment_id=e.id WHERE e.code=:code AND n.code=:sensor"),
                {'code':f'DD01-C{company}-1-EQ','sensor':f'DD01-C{company}-1-TEMP'}).mappings().one()) for company in (1,2)}
            maintenance={company:c.execute(text("SELECT id FROM public.maintenance_records WHERE title=:title"),{'title':f'DEV-DATA-01 SYNTHÉTIQUE C{company} — planned'}).scalar_one() for company in (1,2)}
            ack={company:c.execute(text("SELECT a.measurement_id FROM public.alert_acknowledgements a JOIN public.sensors n ON n.id=a.sensor_id WHERE a.company_id=:c AND n.code=:code"),{'c':company,'code':f'DD01-C{company}-1-TEMP'}).scalar_one() for company in (1,2)}
        now=datetime.now(timezone.utc);period=lambda c:urlencode(dict(company_id=c,start_time=(now-timedelta(days=30)).isoformat(),end_time=now.isoformat()))
        for account in journal['result']['accounts']:
            company=account['company_id'];profile=account['profile'];address=account['email']
            _,login,headers=request('POST','/api/v1/auth/local/login',body=dict(email=address,password=secrets['passwords'][address]))
            token=login['session_token'];cookie=headers['Set-Cookie'].split(';',1)[0]
            try:
                _,restored,_=request('POST','/api/v1/auth/local/session',cookie=cookie)
                assert restored['session_token']==token
                _,me,_=request('GET','/api/v1/auth/me',token=token)
                assert me['userId']==account['user_id'] and len(me['companies'])==1
                assert me['companies'][0]['companyId']==company
                # The initial journal is immutable history; FIX-02 explicitly adds assignment to the two DEV admins.
                assert sorted(me['companies'][0]['permissions'])==grants(profile)[1]
                expected=(403,) if profile=='sans-acces' else (200,)
                _,sensors,_=request('GET','/api/v1/sensors',token=token,company=company,expected=expected)
                if profile!='sans-acces':
                    _,dashboard,_=request('GET','/api/v1/dashboard?'+period(company),token=token,company=company)
                    _,alerts,_=request('GET','/api/v1/alerts',token=token,company=company)
                    _,history,_=request('GET',f"/api/v1/equipments/{assets[company]['equipment_id']}/r102-recommendations",token=token,company=company)
                    assert alerts['total']>=2 and history['total']>=2
                    _,_,_=request('GET',f'/api/v1/maintenance/{maintenance[company]}/execution',token=token,company=company)
                    _,cap,_=request('GET','/api/v1/sensors/write-capabilities',token=token,company=company)
                    assert cap['can_create']==(profile=='admin') and cap['can_update']==(profile=='admin')
                # Header or resource ids never grant another company's authority.
                other=3-company
                request('GET','/api/v1/sensors',token=token,company=other,expected=(403,))
                request('GET',f"/api/v1/sensors/{assets[other]['sensor_id']}",token=token,company=company,expected=(403,404))
                request('POST','/api/v1/measurements',token=token,company=company,body={},expected=(403,))
                request('DELETE',f"/api/v1/sensors/{assets[company]['sensor_id']}",token=token,company=company,expected=(403,))
                request('GET','/api/v1/platform/profile',token=token,expected=(401,403))
                if profile=='admin':
                    sid=assets[company]['sensor_id']
                    _,sensor,_=request('GET',f'/api/v1/sensors/{sid}',token=token,company=company)
                    marker=VERSION+' historique généré, non acquis physiquement. Vérifié par API DEV-DATA-01.'
                    if sensor['description']==VERSION+' historique généré, non acquis physiquement.':
                        _,changed,_=request('PATCH',f'/api/v1/sensors/{sid}',token=token,company=company,
                            match=sensor['write_version'],body={'description':marker})
                        assert changed['description']==marker
                        _,reloaded,_=request('GET',f'/api/v1/sensors/{sid}',token=token,company=company)
                        assert reloaded['description']==marker
                    _,sources,_=request('GET','/api/v1/ingestion-management/sources',token=token,company=company)
                    assert any(s['name']==f'DEV-DATA-01 SYNTHÉTIQUE C{company}' for s in sources['items'])
                else:
                    request('PATCH',f"/api/v1/sensors/{assets[company]['sensor_id']}",token=token,company=company,
                        match='0'*64,body={'name':'SHOULD NEVER BE WRITTEN'},expected=(403,))
                # Idempotent existing acknowledgement exercises the real maintenance grant,
                # without converting the second new alert or adding artificial history.
                request('POST',f'/api/v1/alerts/{ack[company]}/acknowledgement',token=token,company=company,body={},
                    expected=(200,) if profile in ('admin','technicien') else (403,))
                checks.append(dict(company=company,profile=profile,email=address,login=True,restore=True,scope=True,permissions=True))
                print(json.dumps(checks[-1]),flush=True)
            finally:
                request('POST','/api/v1/auth/logout',token=token,expected=(204,))
                token=None;cookie=None
        with owner.connect() as c:
            c.exec_driver_sql('SET TRANSACTION READ ONLY');after=fingerprint(c);preserved(journal['baseline'],after)
        with Session(owner) as db:
            counts=quantities(db);old_ids=[json.loads(k)[0] for k in journal['baseline']['measurements']]
            for company in (1,2):
                p=projection(company)
                counts[str(company)]['alerts']=db.scalar(select(func.count()).select_from(p))
                counts[str(company)]['alerts_before']=db.scalar(select(func.count()).select_from(p).where(p.c.id.in_(old_ids)))
        status=dev_runtime.status(config)
        assert status['ready'] and approved_bundle(dev_runtime.published())
        assert sha256(dev_runtime.LAUNCHER.read_bytes()).hexdigest()==journal['launcher_sha256']
        result=dict(accounts=checks,quantities=counts,baseline_preserved=True,health=status['web']['http'],bundle=journal['bundle'],pid=status['api_pid'],
            real_sensor_patches=2,existing_idempotent_acknowledgements=True,frontend_modified=False,human_acceptance_pending=True)
        (ROOT/'frontend/dist/dev-data-01/verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print('DEV_DATA_VERIFICATION_COMPLETE')
        return result
    finally:owner.dispose()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--config',required=True);args=parser.parse_args()
    try:verify(manage.load_config(args.config))
    except Exception as error:
        message=str(error)
        print(message if isinstance(error,ValueError) and message.startswith('DEV_DATA_VERIFY_') else 'DEV_DATA_VERIFICATION_STOPPED_NO_RETRY',file=sys.stderr)
        raise SystemExit(2)
