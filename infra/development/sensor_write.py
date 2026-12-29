"""Explicit opt-in extension on the existing pinned DEV. No reset/provisioning.

plan/check are read-only; apply needs an explicit company/membership and is one
owner transaction. Application startup never migrates or grants authority.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[2]/'backend')]
import auth_mvp
import manage
from sqlalchemy import text
from app import permissions_management_activation
from app.auth_mvp import require
from app.sensor_write_activation import SQL_PATH, install, qualify


def target(connection, membership, company):
    rows = connection.execute(text('''SELECT m.id,m.user_id,m.company_id,m.role
        FROM public.company_memberships m JOIN public.local_users u ON u.id=m.user_id
        WHERE m.id=:membership AND m.company_id=:company AND m.state='active' AND u.state='active'
          AND m.role IN ('technician','company_admin')
          AND (SELECT count(*) FROM public.membership_permissions p WHERE p.membership_id=m.id
              AND p.role=m.role AND p.permission IN ('assets:read','companies:read'))=2
        FOR UPDATE OF u,m'''),dict(membership=membership,company=company)).mappings().all()
    require(len(rows)==1)
    return dict(rows[0])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('plan','apply','check'))
    parser.add_argument('--config',required=True)
    parser.add_argument('--membership-id',type=int)
    parser.add_argument('--company-id',type=int)
    args=parser.parse_args()
    config=manage.load_config(args.config)
    owner=auth_mvp.engine(config,'migrator')
    try:
        if args.action=='plan':
            with owner.connect() as c:
                c.exec_driver_sql('SET TRANSACTION READ ONLY')
                auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
                permissions_management_activation.qualify(c)
            print(json.dumps(dict(extension='SEN-WRITE-01:v1',sql_sha256=sha256(SQL_PATH.read_bytes()).hexdigest(),
                membership_id=args.membership_id,company_id=args.company_id,applied=False)))
        elif args.action=='apply':
            require(type(args.membership_id) is int and args.membership_id>0 and type(args.company_id) is int and args.company_id>0)
            with owner.begin() as c:
                auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
                permissions_management_activation.qualify(c)
                c.exec_driver_sql("SET LOCAL lock_timeout='5s'")
                c.exec_driver_sql("SET LOCAL statement_timeout='30s'")
                selected=target(c,args.membership_id,args.company_id)
                install(c)
                c.execute(text('INSERT INTO public.sensor_write_grants (membership_id,can_create,can_update) VALUES (:member,true,true)'),
                    dict(member=selected['id']))
            # A failure here must never trigger an automatic apply retry.
            with owner.connect() as c:
                c.exec_driver_sql('SET TRANSACTION READ ONLY')
                auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
                qualify(c)
            print(json.dumps(dict(extension='SEN-WRITE-01:v1',committed=True,independently_verified=True,grant=selected)))
        else:
            with owner.connect() as c:
                c.exec_driver_sql('SET TRANSACTION READ ONLY')
                auth_mvp.identity(c,config,'migrator',revision='rbac_042_permissions')
                qualify(c)
            print(json.dumps(dict(extension='SEN-WRITE-01:v1',qualified=True)))
    finally:
        owner.dispose()


if __name__=='__main__':
    main()
