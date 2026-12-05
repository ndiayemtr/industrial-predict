"""Generic platform lifecycle, explicitly approved. Never a tenant-grant command."""
import argparse,getpass,hashlib,io,json,sys,warnings
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'backend'))
from alembic.config import Config
from alembic import command

def configuration():
    cfg=Config();cfg.set_main_option('script_location',str(Path(__file__).resolve().parents[2]/'backend/admin_migrations'))
    cfg.attributes['admin01_explicit']=True;return cfg

def render():
    cfg=configuration();cfg.output_buffer=io.StringIO();command.upgrade(cfg,'admin_0001',sql=True);return cfg.output_buffer.getvalue()

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=('sql','migrate','bootstrap','revoke'))
    p.add_argument('--config');p.add_argument('--plan');p.add_argument('--operator-email');p.add_argument('--target-user-id',type=int);p.add_argument('--reason')
    a=p.parse_args()
    if a.action=='sql':print(render());return
    if not a.config:p.error('--config required')
    import manage
    from auth_mvp import engine,identity,confirm
    from sqlalchemy.orm import Session
    from app.platform_activation import qualify
    config=manage.load_config(a.config)
    plan=None
    if a.action=='bootstrap':
        if not a.plan or not a.operator_email:p.error('--plan and --operator-email required')
        from app.schemas.platform_admin import BootstrapPlan
        plan=BootstrapPlan.model_validate_json(Path(a.plan).read_text(encoding='utf-8'))
    if a.action=='revoke' and (not a.operator_email or not a.target_user_id or not a.reason):p.error('--operator-email, --target-user-id and --reason required')
    details=dict(action=a.action,sql_sha256=hashlib.sha256(render().encode()).hexdigest(),
        plan=plan.model_dump() if plan else None,operator=a.operator_email,target=a.target_user_id,reason=a.reason)
    print(json.dumps(details,ensure_ascii=False,indent=2))
    confirm('ADMIN01-'+a.action.upper(),details)
    operator_password=beneficiary_password=None
    if a.action!='migrate':
        with warnings.catch_warnings():
            warnings.simplefilter('error',getpass.GetPassWarning)
            operator_password=getpass.getpass('Mot de passe opérateur local : ')
            if a.action=='bootstrap':
                beneficiary_password=getpass.getpass('Mot de passe du bénéficiaire : ')
                if beneficiary_password!=getpass.getpass('Confirmer : '):raise ValueError('PASSWORD_CONFIRMATION_REQUIRED')
    owner=engine(config,'migrator')
    try:
        with owner.begin() as c:
            identity(c,config,'migrator',revision='rbac_042_permissions')
            if a.action=='migrate':
                cfg=configuration();cfg.attributes.update(connection=c,admin01_dev_config=config);command.upgrade(cfg,'admin_0001');qualify(c)
            else:
                qualify(c)
                from app.services.platform_bootstrap import bootstrap_first,revoke_authority
                with Session(bind=c,autoflush=False,join_transaction_mode='rollback_only') as db:
                    if a.action=='bootstrap':result=bootstrap_first(db,operator_email=a.operator_email,operator_password=operator_password,plan=plan,beneficiary_password=beneficiary_password)
                    else:result=revoke_authority(db,operator_email=a.operator_email,operator_password=operator_password,target_user_id=a.target_user_id,reason=a.reason)
        print(json.dumps(dict(committed=True,**(result if a.action!='migrate' else dict(revision='admin_0001')))))
    finally:operator_password=beneficiary_password=None;owner.dispose()

if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt):print('ADMIN01_REFUSED; no automatic retry');raise SystemExit(1) from None
