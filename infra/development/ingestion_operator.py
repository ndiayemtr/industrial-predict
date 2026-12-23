"""Qualified owner operations; no manual SQL, plaintext file, argv secret or auto grant."""
import argparse
from datetime import datetime, timezone
import getpass
from pathlib import Path
import sys
sys.path[:0] = [str(Path(__file__).resolve().parents[2] / 'backend'), str(Path(__file__).resolve().parent)]
from sqlalchemy import text
from app.schemas.ingestion import SourceCommand, parse_json
from app.services.ingestion import provision, change_credential


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('provision', 'rotate', 'revoke'))
    parser.add_argument('--config', required=True)
    parser.add_argument('--source-config', help='Non-secret strict JSON source configuration')
    parser.add_argument('--source-id')
    parser.add_argument('--company-id', type=int)
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.error('Interactive private terminal required; do not redirect output or record this session')
    if args.action == 'provision':
        if not args.source_config or args.source_id or args.company_id:
            parser.error('provision requires only --source-config in addition to --config')
        raw = Path(args.source_config).read_bytes()
        if len(raw) > 65536:
            parser.error('Source configuration exceeds 64 KiB')
        source_config = SourceCommand.model_validate(parse_json(raw))
        plan = dict(action=args.action, company_id=source_config.company_id, permissions=source_config.permissions,
                    sensor_ids=sorted({m.sensor_id for m in source_config.mapping.values()}))
    else:
        if not args.source_id or not args.company_id or args.source_config:
            parser.error('rotate/revoke require --source-id and --company-id')
        plan = dict(action=args.action, company_id=args.company_id, source_id=args.source_id)
    import manage, auth_mvp
    from app.ingestion_activation import qualify
    from sqlalchemy.orm import Session
    config = manage.load_config(args.config)
    auth_mvp.confirm('ING012-OPERATOR', plan)
    engine = auth_mvp.engine(config, 'migrator')
    token = None
    try:
        with engine.begin() as c:
            auth_mvp.identity(c, config, 'migrator', revision='rbac_042_permissions')
            qualify(c)
            c.exec_driver_sql('SET LOCAL search_path TO public, pg_catalog')
            c.exec_driver_sql("SET LOCAL lock_timeout='3s'")
            actor = c.execute(text('SELECT current_user')).scalar_one() + ':' + getpass.getuser()
            with Session(c) as db:
                now = datetime.now(timezone.utc)
                if args.action == 'provision':
                    source, token = provision(db, source_config, actor, now)
                    identifier = source.id
                else:
                    identifier = args.source_id
                    token = change_credential(db, identifier, args.company_id, actor, now, revoke=args.action == 'revoke')
                db.flush()
        # Emit only after the outer transaction committed successfully.
        print('Source: ' + identifier)
        if token:
            print('Credential shown once. Store in your secret manager; never paste into a report:')
            print(token)
        else:
            print('Source revoked; existing evidence retained.')
    finally:
        token = None
        engine.dispose()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        print('ING012_OPERATOR_FAILED; no credential disclosed. Check the qualified destination and operation.', file=sys.stderr)
        raise SystemExit(2)
