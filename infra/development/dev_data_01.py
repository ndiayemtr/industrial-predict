"""Guarded insert-only enrichment of the one existing daily DEV. Never starts services."""
import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'backend'),str(Path(__file__).resolve().parent)]
import manage, auth_mvp, dev_runtime
from sqlalchemy import text
from sqlalchemy.orm import Session
from dev_data import VERSION, PROFILES, email, fingerprint, preserved, owned, existing_owned, populate, quantities

APPROVED_BUNDLES = (
    dict(name='main-EZMLZW4E.js', sha256='8f2fc3b29a75362bbb6184f9e3a8d6b20722b12b817205290c05673eec05b743',
         index_sha256='a188a69f405e0d8bd1c5e99b90ed5c47ee062b451d11a3b173637a64fb7700e1'),
    dict(name='main-SFCVEQZI.js', sha256='0e8515d7b70bebc2106a213acfa9896166b6e20865e87fe651dfc0f78daccce8',
         index_sha256='47f6b49077cd0e1e944778d07a9afa8c7e25569f84a9e60390fd10f7d583ca4c'),
    dict(name='main-4B23ZCT3.js', sha256='0de716017a114c2651ee2e67e6c4677a168939e0c15bbbb0855693fa982d2b23',
         index_sha256='a86b9bd6fb76f8798c43cf0468fae8fe5771baabe49f71f105bccd822486ffe1'),
)


def approved_bundle(bundle):
    return bundle in APPROVED_BUNDLES


def save(path, value):
    pending=path.with_suffix(path.suffix+'.pending')
    pending.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(pending,path)


def secure_directory(path):
    if os.name!='nt':raise ValueError('DEV_DATA_WINDOWS_PRIVATE_STORAGE_REQUIRED')
    path.mkdir(parents=True,exist_ok=True)
    user=subprocess.check_output(['whoami'],text=True).strip()
    result=subprocess.run(['icacls',str(path),'/inheritance:r','/grant:r',user+':(OI)(CI)F','SYSTEM:(OI)(CI)F'],capture_output=True)
    if result.returncode:raise ValueError('DEV_DATA_PRIVATE_ACL_FAILED')


def reconcile(state, current):
    preserved(state['baseline'],current)
    expected=state.get('owned',{})
    if state['phase']=='complete':
        changed=existing_owned(expected,current)
        return dict(action='unchanged',manually_changed_owned_rows=changed)
    if state['phase']=='pending':
        total=sum(len(rows) for rows in expected.values())
        present=sum(key in current.get(table,{}) for table,rows in expected.items() for key in rows)
        if not total:raise ValueError('DEV_DATA_EMPTY_PENDING_JOURNAL')
        if present==total:
            existing_owned(expected,current);state['phase']='complete'
            return dict(action='commit-independently-confirmed',manually_changed_owned_rows=existing_owned(expected,current))
        # No automatic retry, even when nothing is visible after an uncertain commit.
        raise ValueError('DEV_DATA_PENDING_OUTCOME_REQUIRES_OPERATOR_REVIEW')
    raise ValueError('DEV_DATA_JOURNAL_STATE_REFUSED')


def run(config, action, *, confirm=False):
    # Existing config loader checks localhost/port, volume, database and cluster.
    manage.verify_container(config);manage.verify_volume(config)
    if config['mode']!='local-development':raise ValueError('DEV_DATA_DEV_ONLY')
    status=dev_runtime.status(config)
    if not status['ready'] or not approved_bundle(dev_runtime.published()):raise ValueError('DEV_DATA_DAILY_DEV_REQUIRED')
    if action=='apply' and not confirm:raise ValueError('DEV_DATA_EXPLICIT_CONFIRM_REQUIRED')
    directory=Path(config['_directory'])/'dev-data-01'
    if directory.resolve().is_relative_to(ROOT) or not directory.resolve().is_relative_to(Path(config['_directory']).resolve()):
        raise ValueError('DEV_DATA_PRIVATE_PATH_REFUSED')
    journal=directory/'journal.json';credentials=directory/'comptes-recette.json'
    engine=auth_mvp.engine(config,'migrator')
    try:
        with engine.connect() as c:
            c.exec_driver_sql('SET TRANSACTION READ ONLY')
            auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
            before=fingerprint(c)
        with Session(engine) as db:before_counts=quantities(db)
        if journal.exists():
            if not credentials.is_file():raise ValueError('DEV_DATA_PRIVATE_CREDENTIALS_REQUIRED_NO_RESET')
            state=json.loads(journal.read_text(encoding='utf-8'))
            if state['version']!=VERSION or state['instance_id']!=config['instance_id']:raise ValueError('DEV_DATA_JOURNAL_TARGET_MISMATCH')
            result=reconcile(state,before)
            if action=='apply':save(journal,state)
            return {**result,'quantities':before_counts,'preserved':True,'accounts':state['result']['accounts'],
                    'credentials_file':str(credentials),'new_writes':0}
        if action=='check':raise ValueError('DEV_DATA_NOT_APPLIED')
        if len(before['sensors'])!=9 or len(before['measurements'])!=59:raise ValueError('DEV_DATA_INITIAL_BASELINE_CHANGED')
        if action=='plan':return dict(action='ready',quantities=before_counts,companies=[1,2],profiles=list(PROFILES),new_accounts=8)
        secure_directory(directory)
        if credentials.exists():
            private=json.loads(credentials.read_text(encoding='utf-8'))
            if private['instance_id']!=config['instance_id']:raise ValueError('DEV_DATA_SECRET_TARGET_MISMATCH')
        else:
            private=dict(instance_id=config['instance_id'],anchor=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat(),
                passwords={email(c,p):secrets.token_urlsafe(24) for c in (1,2) for p in PROFILES})
            save(credentials,private)
        with Session(engine,autoflush=False) as db:
            auth_mvp.identity(db.connection(),config,'migrator',revision='rbac_042_permissions')
            db.execute(text('SET LOCAL search_path TO public,pg_catalog'))
            db.execute(text("SET LOCAL lock_timeout='5s'"));db.execute(text("SET LOCAL statement_timeout='30s'"))
            db.execute(text('SELECT pg_advisory_xact_lock(170201,1)'))
            current=fingerprint(db.connection());preserved(before,current)
            # No concurrent additions are silently adopted into this dataset.
            if current!=before:raise ValueError('DEV_DATA_CONCURRENT_CHANGE')
            result=populate(db,anchor=datetime.fromisoformat(private['anchor']),passwords=private['passwords'])
            db.flush();after=fingerprint(db.connection());preserved(before,after)
            state=dict(version=VERSION,instance_id=config['instance_id'],phase='pending',baseline=before,
                owned=owned(before,after),before_quantities=before_counts,result=result,
                bundle=dev_runtime.published(),launcher_sha256=sha256(dev_runtime.LAUNCHER.read_bytes()).hexdigest())
            # Durable outcome journal before the single commit; contains no password/hash/token.
            save(journal,state)
            try:db.commit()
            except Exception:
                raise ValueError('DEV_DATA_COMMIT_UNCONFIRMED_NO_RETRY') from None
        with engine.connect() as c:
            c.exec_driver_sql('SET TRANSACTION READ ONLY');current=fingerprint(c)
        confirmed=reconcile(state,current);save(journal,state)
        return {**confirmed,'result':result,'preserved':True,'credentials_file':str(credentials)}
    finally:engine.dispose()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['plan','apply','check'])
    parser.add_argument('--config',required=True)
    parser.add_argument('--confirm-dev-data-01',action='store_true')
    args=parser.parse_args()
    config=manage.load_config(args.config)
    result=run(config,args.action,confirm=args.confirm_dev_data_01)
    print(json.dumps(result,ensure_ascii=False,default=str))


if __name__=='__main__':
    try:main()
    except Exception as error:
        # Never print a driver exception (could contain credentials/SQL parameters).
        message=str(error)
        print(message if isinstance(error,ValueError) and message.startswith('DEV_DATA_') else 'DEV_DATA_FAILED_NO_RETRY',file=sys.stderr)
        raise SystemExit(2)
