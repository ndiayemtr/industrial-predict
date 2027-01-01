"""ING-REFUS-01 targeted daily DEV delivery checks. No business import or account grants."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import ssl
import subprocess
import sys
import urllib.error
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'infra/development')]
import auth_mvp,manage,dev_runtime
from dev_data import fingerprint
from sqlalchemy import text

OUTPUT=ROOT/'frontend/dist/ing-refus-01'


def dump(name,value):
    OUTPUT.mkdir(parents=True,exist_ok=True)
    (OUTPUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')


def snapshot(config):
    owner=auth_mvp.engine(config,'migrator')
    try:
        with owner.connect() as c:
            c.exec_driver_sql('SET TRANSACTION READ ONLY')
            auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
            rows=fingerprint(c)
    finally:owner.dispose()
    admin=ROOT.parent/'industrial-predict-admin-01'
    admin_head=subprocess.check_output(['git','-C',str(admin),'rev-parse','HEAD'],text=True).strip()
    admin_status=subprocess.check_output(['git','-C',str(admin),'status','--porcelain'],text=True)
    launcher=sha256(dev_runtime.LAUNCHER.read_bytes()).hexdigest()
    return dict(rows=rows,launcher_sha256=launcher,admin_head=admin_head,admin_status=admin_status,bundle=dev_runtime.published())


def compare(config):
    before=json.loads((OUTPUT/'baseline.json').read_text(encoding='utf-8'))
    after=snapshot(config)
    assert before['rows']==after['rows'],'DELIVERY_BUSINESS_OR_GRANTS_CHANGED'
    for field in ('admin_head','admin_status','launcher_sha256'):
        assert before[field]==after[field],'DELIVERY_ADMIN_OR_LAUNCHER_CHANGED'
    return dict(business_tables_unchanged=len(after['rows']),sensors=len(after['rows']['sensors']),
        measurements=len(after['rows']['measurements']),admin_unchanged=True,grants_unchanged=True,launcher_unchanged=True)


def verify(config):
    before=compare(config)
    ca=Path(config['b2b_transport']['sslrootcert'])
    assert sha256(ca.read_bytes()).hexdigest().lower()==config['b2b_transport']['ca_sha256'].lower()
    tls=ssl.create_default_context(cafile=str(ca))
    def request(method,path,token=None,company=None,body=None,cookie=None,expected=200):
        headers={'Origin':dev_runtime.ORIGIN,'Cache-Control':'no-store','Connection':'close'}
        if token:headers['Authorization']='Bearer '+token
        if cookie:headers['Cookie']=cookie
        if company:headers['X-Company-ID']=str(company)
        raw=None if body is None else json.dumps(body,allow_nan=False).encode()
        if raw is not None:headers['Content-Type']='application/json'
        req=urllib.request.Request(dev_runtime.ORIGIN+path,data=raw,method=method,headers=headers)
        try:response=urllib.request.urlopen(req,context=tls,timeout=30)
        except urllib.error.HTTPError as error:response=error
        with response:
            content=response.read()
            assert response.code==expected,'DELIVERY_HTTP_'+str(response.code)+'_'+path.split('?')[0].replace('/','_').replace('-','_').upper()
            return json.loads(content) if content else None,response.headers
    private=Path(config['_directory'])/'dev-data-01'
    journal=json.loads((private/'journal.json').read_text(encoding='utf-8'))
    secrets=json.loads((private/'comptes-recette.json').read_text(encoding='utf-8'))
    assert journal['phase']=='complete' and journal['instance_id']==config['instance_id']==secrets['instance_id']
    owner=auth_mvp.engine(config,'migrator')
    try:
        with owner.connect() as c:
            c.exec_driver_sql('SET TRANSACTION READ ONLY')
            auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
            from app.ingestion_activation import qualify_management
            qualify_management(c)
            sources={company:c.execute(text("SELECT id FROM public.ingestion_sources WHERE company_id=:company AND revoked_at IS NULL AND config->>'access_mode'='CSV_ONLY' ORDER BY id LIMIT 1"),dict(company=company)).scalar_one() for company in (1,2)}
        checks=[];created={}
        path='/api/v1/ingestion-management/refusals'
        for account in journal['result']['accounts']:
            company=account['company_id'];profile=account['profile'];email=account['email']
            login,headers=request('POST','/api/v1/auth/local/login',body=dict(email=email,password=secrets['passwords'][email]))
            token=login['session_token']
            try:
                restored,_=request('POST','/api/v1/auth/local/session',cookie=headers['Set-Cookie'].split(';',1)[0])
                assert restored['session_token']==token,'DELIVERY_RESTORE_TOKEN_MISMATCH'
                page,_=request('GET',path,token=token,company=company,expected=403 if profile=='sans-acces' else 200)
                if profile!='sans-acces':
                    assert page['company_id']==company and all(r['company_id']==company for r in page['items']),'DELIVERY_PAGE_SCOPE'
                if profile!='sans-acces' and 3-company in created:
                    request('GET',path+'/'+created[3-company],token=token,company=company,expected=404)
                request('GET',path,token=token,company=3-company,expected=403)
                request('POST','/api/v1/measurements',token=token,company=company,body={},expected=403)
                if profile=='admin':
                    result,_=request('POST','/api/v1/ingestion-management/csv/preview',token=token,company=company,
                        body=dict(source_id=sources[company],profile='csv-v1-comma-dot',filename='ING-REFUS-01.csv',content_base64=base64.b64encode(b'sensor_ref\n').decode()),expected=422)
                    rid=result['detail']['correlation_id'];created[company]=rid
                    detail,_=request('GET',path+'/'+rid,token=token,company=company)
                    assert detail['refusal']['code']=='CSV_HEADERS_INVALID' and detail['refusal']['diagnostics']['missing_columns']==['observed_at','value','unit','quality'],'DELIVERY_DIAGNOSTIC_MISMATCH'
                    request('GET',path+'?channel=CSV_PREVIEW&code=CSV_HEADERS_INVALID&source_id='+sources[company],token=token,company=company)
                elif profile!='sans-acces':
                    request('POST','/api/v1/ingestion-management/csv/preview',token=token,company=company,body={},expected=403)
                checks.append(dict(company=company,profile=profile,login_restore=True,read_allowed=profile!='sans-acces',cross_company_denied=True,direct_measurement_write_denied=True))
            finally:request('POST','/api/v1/auth/logout',token=token,expected=204)
        with owner.connect() as c:
            c.exec_driver_sql('SET TRANSACTION READ ONLY')
            for company,rid in created.items():
                row=c.execute(text('SELECT company_id,source_id,status FROM public.ingestion_refusals WHERE id=:id'),dict(id=rid)).one()
                assert tuple(row)==(company,sources[company],422),'DELIVERY_PERSISTED_REFUSAL_MISMATCH'
        build=ROOT/'frontend/dist/ing-refus-01-build/browser'
        static_count=0
        for file in sorted(build.rglob('*')):
            if not file.is_file() or file.suffix not in ('.js','.css'):continue
            relative=file.relative_to(build).as_posix()
            req=urllib.request.Request(dev_runtime.ORIGIN+'/'+relative,headers={'Connection':'close'})
            with urllib.request.urlopen(req,context=tls,timeout=30) as response:
                assert response.code==200 and sha256(response.read()).digest()==sha256(file.read_bytes()).digest(),'DELIVERY_STATIC_HASH_MISMATCH'
            static_count+=1
        result=dict(preservation=compare(config),accounts=checks,server_csv_refusals_persisted=len(created),
            storage_qualified=True,static_https_hash_checks=static_count,status=dev_runtime.status(config),human_acceptance_pending=True)
        assert result['status']['ready']
        dump('verification.json',result)
        print(json.dumps(result,ensure_ascii=False))
    finally:owner.dispose()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('snapshot','compare','migration-check','migrate','verify'))
    parser.add_argument('--config',required=True)
    args=parser.parse_args();config=manage.load_config(args.config)
    try:
        if args.action=='snapshot':
            if (OUTPUT/'baseline.json').exists():raise ValueError('DELIVERY_BASELINE_ALREADY_EXISTS')
            value=snapshot(config);dump('baseline.json',value)
            print(json.dumps(dict(baseline_tables=len(value['rows']),sensors=len(value['rows']['sensors']),measurements=len(value['rows']['measurements']),admin_head=value['admin_head'],admin_clean=not value['admin_status'])))
        elif args.action=='compare':print(json.dumps(compare(config)))
        elif args.action in ('migration-check','migrate'):
            compare(config)
            from ingestion_migrate import apply
            apply(config,dry_run=args.action=='migration-check')
            print(json.dumps(dict(action=args.action,preservation=compare(config))))
        else:verify(config)
    except Exception as error:
        import re
        diagnostic=str(error) if isinstance(error,(ValueError,AssertionError)) and re.fullmatch(r'[A-Z0-9_]+',str(error)) else type(error).__name__
        print('ING_REFUSAL_DELIVERY_STOPPED:'+diagnostic,file=sys.stderr)
        raise SystemExit(2)
