"""Prepare/run the EXISTING backup evidence protocol for installed B2B DEV.

No operation on import. Backup and isolated recovery each require a separate
interactive confirmation BEFORE connecting or writing evidence. No schema,
role, database, certificate or provisioning is created by this launcher.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import hashlib
import os
import re
import shutil
import subprocess

import manage
import b2b_policy as policy
from b2b_deployment import (Deployment, ARCHIVE, require, digest, write_receipt,
                            read_receipt, restored_snapshot_matches)

STAGES = frozenset(('PREPARE', 'CONNECT', 'IDENTITY', 'SQL_CHECK', 'PG_DUMP',
                    'ARCHIVE_VERIFY', 'RECEIPT', 'CLOSE'))
WINDOWS_CONSOLE = sys.platform == 'win32'


def confirm_interactive(action, plan, *, archive_hash='none'):
    """Read an explicit console line on Windows, never a pipe/closed stdin.

    Preserve the existing action/plan/archive binding and exact comparison.
    Blank input, EOF, unavailable console and redirected streams fail closed;
    no retry, trimming, default approval or fallback input source is used.
    """
    if not WINDOWS_CONSOLE:
        return manage.b2b_confirm(action, plan, archive_hash=archive_hash)
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError('B2B requires an interactive operator terminal')
    token = f'{action} {policy.digest(policy.canonical(plan))} {archive_hash}'
    with open('CONIN$', 'r', encoding='utf-8', newline=None) as console:
        if not console.isatty():
            raise ValueError('B2B requires an interactive operator console')
        print('Review destination, exact release and private backup/restore evidence before proceeding.')
        print('This confirms only this operation. Type exactly: ' + token)
        print('Confirmation: ', end='', flush=True)
        line = console.readline()
    if not line or not line.endswith('\n'):
        raise EOFError('B2B confirmation ended without an entered line')
    answer = line[:-1]
    if answer.endswith('\r'):
        answer = answer[:-1]
    if not answer or answer != token:
        raise ValueError('B2B human confirmation missing')


def backup_pgtool(config, name, arguments, *, role='migrator'):
    """Local backup/recovery only: clients 17.10 or 17.12, never PostgreSQL 18.

    Server identity stays pinned to 17.10 by the existing Deployment checks.
    All TLS, credentials, argv, error and archive handling stays in b2b_pgtool.
    """
    return manage.b2b_pgtool(config, name, arguments, role=role, allow_client_17_12=True)


class InstalledDevBackup(Deployment):
    def __init__(self, config):
        self.stage = 'PREPARE'
        super().__init__(manage, config)
        # Keep the captured destination, schema/ACL/lock checks, hashes and the
        # existing isolated restore inventory. Never relabel a pre-install proof.
        self.plan = {**self.plan, 'operation': 'auth-local-installed-dev-backup-v1',
                     'required_lock_state': 'granted',
                     'backup_executor_sha256': policy.file_digest(Path(__file__))}

    def confirm(self, action, directory, **binding):
        token_plan = {'plan': self.plan, 'bundle': str(directory), **binding}
        print(json.dumps(token_plan, sort_keys=True, indent=2))
        confirm_interactive(action, token_plan, archive_hash=binding.get('archive_sha256', 'none'))

    def backup(self, directory):
        self.stage = 'PREPARE'
        directory = self.directory(directory, existing=False)
        require(not directory.exists(), 'Evidence bundle already exists')
        self.confirm('BACKUP-INSTALLED-DEV', directory)
        directory.mkdir(parents=False)
        engine = None
        failed = False
        try:
            engine = self.engine('migrator')
            self.stage = 'CONNECT'
            with engine.connect().execution_options(isolation_level='REPEATABLE READ') as c, c.begin():
                self.stage = 'SQL_CHECK'
                c.exec_driver_sql('SET TRANSACTION READ ONLY')
                self.stage = 'IDENTITY'
                self.identity(c, 'migrator')
                self.stage = 'SQL_CHECK'
                require(self.state(c) == 'granted', 'Installed B2B grants/locks required')
                snapshot, acl = self.snapshot(c), self.acl(c)
                exported = c.exec_driver_sql('SELECT pg_export_snapshot()').scalar_one()
                archive = directory / ARCHIVE
                self.stage = 'PG_DUMP'
                backup_pgtool(self.config, 'pg_dump', ['--dbname=' + self.config['database'],
                    '--format=custom', '--snapshot=' + exported, '--file=' + str(archive)])
                self.stage = 'ARCHIVE_VERIFY'
                require(archive.is_file() and archive.stat().st_size > 0, 'Empty archive')
                (directory/'archive-toc.txt').write_bytes(backup_pgtool(self.config, 'pg_restore', ['--list', str(archive)]))
                backup_pgtool(self.config, 'pg_restore', ['--file=' + str(directory/'archive-readback.sql'), str(archive)])
                require(self.snapshot(c) == snapshot and self.acl(c) == acl, 'Source snapshot/sequence drift')
                self.stage = 'CLOSE'
            self.stage = 'RECEIPT'
            return write_receipt(directory, 'backup', self.plan, archive_sha256=policy.file_digest(archive),
                                 snapshot=snapshot, acl=acl)
        except Exception:
            failed = True
            raise
        finally:
            if engine is not None:
                if failed:
                    # Cleanup must not replace the first failing control.
                    try:
                        engine.dispose()
                    except Exception:
                        pass
                else:
                    self.stage = 'CLOSE'
                    engine.dispose()

    def rehearse(self, directory):
        directory = self.directory(directory)
        backup, stamp = self.backup_evidence(directory)  # Existing hash + <=24h checks.
        require(not (directory/'restore-intent.json').exists(), 'No automatic recovery repeat')
        destination = self.restore_inventory()  # Existing distinct, preapproved DB; never DEV.
        self.confirm('RESTORE-ISOLATED-INSTALLED-DEV', directory, backup_sha256=stamp,
            archive_sha256=backup['archive_sha256'],
            restore_destination={k: destination[k] for k in ('database','database_oid','instance_id','cluster_identifier')})
        # The installed dump contains b2b_lock-owned functions. Restore their
        # existing owners/ACLs with approved admin authority, never --no-owner,
        # role grants, --clean, --create, or a restore into the source database.
        engine = self.engine('admin', destination)
        try:
            with engine.connect() as c, c.begin():
                c.exec_driver_sql('SET TRANSACTION READ ONLY')
                self.identity(c, 'admin', destination, empty=True)
            current, current_stamp = self.backup_evidence(directory)
            require(current == backup and current_stamp == stamp, 'Approved archive changed')
            write_receipt(directory, 'restore-intent', self.plan, backup_sha256=stamp)
            backup_pgtool(destination, 'pg_restore', ['--dbname=' + destination['database'],
                '--exit-on-error', '--single-transaction', str(directory/ARCHIVE)], role='admin')
            with engine.connect() as c, c.begin():
                c.exec_driver_sql('SET TRANSACTION READ ONLY')
                self.identity(c, 'admin', destination)
                require(self.state(c) == 'granted', 'Recovered B2B contracts mismatch')
                restored = self.snapshot(c)
                require(restored_snapshot_matches(backup['snapshot'], restored)
                    and self.acl(c) == [tuple(r) for r in backup['acl']], 'Recovery proof mismatch')
            self.backup_evidence(directory)
            return write_receipt(directory, 'restore', self.plan, backup_sha256=stamp,
                archive_sha256=backup['archive_sha256'], snapshot=restored, verified=True,
                destination={k: destination[k] for k in ('database','database_oid','instance_id','cluster_identifier')})
        finally:
            engine.dispose()


class AuthMvpBackup(InstalledDevBackup):
    """Full current AUTH-MVP backup; legacy backup/recovery contract unchanged."""
    def __init__(self, config):
        super().__init__(config)
        self.tables = (*self.tables, 'local_credentials', 'local_login_buckets')
        self.plan = {**self.plan, 'operation': 'auth-mvp-complete-dev-backup-v1',
                     'revision': 'perm_0001_companies_update', 'tables': sorted(self.tables)}
        self.plan.pop('required_lock_state', None)
        self.plan['restore_database'] = None

    def engine(self, role, inventory=None):
        require(role == 'migrator' and inventory is None, 'Backup source only')
        from auth_mvp import engine
        return engine(self.config, role)

    def identity(self, connection, role, inventory=None, *, empty=False):
        require(role == 'migrator' and inventory is None and not empty, 'Backup source only')
        from auth_mvp import identity
        from app.invitation_activation import before
        result = identity(connection, self.config, role, revision=self.plan['revision'])
        before(connection)
        tables = dict(connection.exec_driver_sql("SELECT schemaname||'.'||tablename,tableowner FROM pg_catalog.pg_tables WHERE schemaname !~ '^pg_' AND schemaname<>'information_schema'").all())
        require(tables == {'public.' + t: 'ui47_migrator' for t in self.tables}, 'Full table inventory required')
        sequences = dict(connection.exec_driver_sql("SELECT sequencename,sequenceowner FROM pg_catalog.pg_sequences WHERE schemaname='public'").all())
        require(sequences == {s:'ui47_migrator' for s in self.m.BUSINESS_SEQUENCES | self.m.B2B_SEQUENCES}, 'Sequence inventory mismatch')
        return result

    def snapshot(self, connection):
        result = super().snapshot(connection)
        for table, key in (('local_credentials','user_id'), ('local_login_buckets','bucket')):
            fingerprint, count = hashlib.sha256(), 0
            for row in connection.exec_driver_sql(f'SELECT row_to_json(t)::text FROM public.{table} t ORDER BY {key}').scalars():
                raw = row.encode('utf-8'); fingerprint.update(len(raw).to_bytes(8,'big') + raw); count += 1
            result['b2b_rows'][table] = {'count':count, 'sha256':fingerprint.hexdigest()}
        return result

    @staticmethod
    def clients():
        versions = {}
        for name in ('pg_dump','pg_restore'):
            executable = shutil.which(name)
            require(executable is not None, 'Backup client missing')
            result = subprocess.run([executable,'--version'],capture_output=True,text=True,check=True,timeout=5)
            require(re.fullmatch(re.escape(name) + r' \(PostgreSQL\) 17\.(?:10|12)(?:[ \t]+\([^\r\n]*\))?', result.stdout.strip()) is not None, 'Backup client mismatch')
            versions[name] = result.stdout.strip()
        return versions

    @staticmethod
    def protect_directory(directory):
        require(os.name == 'nt', 'Windows private bundle required')
        # No secret exists in this new directory until this DACL is established.
        import base64
        script = r'''
$ErrorActionPreference='Stop'
try {
 $p=$env:IP_BACKUP_DIRECTORY
 $sid=[System.Security.Principal.WindowsIdentity]::GetCurrent().User
 $acl=[System.Security.AccessControl.DirectorySecurity]::new()
 $acl.SetOwner($sid); $acl.SetAccessRuleProtection($true,$false)
 $acl.AddAccessRule([System.Security.AccessControl.FileSystemAccessRule]::new($sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
 Set-Acl -LiteralPath $p -AclObject $acl
 $actual=Get-Acl -LiteralPath $p
 if (-not $actual.AreAccessRulesProtected -or $actual.GetOwner([System.Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) { throw 'DENIED' }
 foreach($rule in $actual.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier])) {
  if($rule.IdentityReference.Value -ne $sid.Value -or $rule.AccessControlType -ne 'Allow') { throw 'DENIED' }
 }
 [Console]::Write('OK')
} catch { exit 1 }
'''
        executable = Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
        environment = {k:v for k,v in os.environ.items() if k.lower() != 'psmodulepath'}
        environment['IP_BACKUP_DIRECTORY'] = str(directory)
        result = subprocess.run([str(executable),'-NoProfile','-NonInteractive','-EncodedCommand',
            base64.b64encode(script.encode('utf-16-le')).decode('ascii')],env=environment,capture_output=True,timeout=15)
        require(result.returncode == 0 and result.stdout == b'OK', 'Private backup DACL required')

    def validate_toc(self, toc):
        tables = set(re.findall(r'\bTABLE public ([a-z0-9_]+) ',toc))
        data = set(re.findall(r'\bTABLE DATA public ([a-z0-9_]+) ',toc))
        sequences = set(re.findall(r'\bSEQUENCE SET public ([a-z0-9_]+) ',toc))
        require(tables == set(self.tables) and data == set(self.tables), 'Incomplete archive table coverage')
        require(sequences == self.m.BUSINESS_SEQUENCES | self.m.B2B_SEQUENCES, 'Incomplete archive sequence coverage')
        return {'tables':sorted(tables),'table_data':sorted(data),'sequences':sorted(sequences)}

    def backup(self, directory):
        self.stage = 'PREPARE'
        directory = self.directory(directory, existing=False)
        require(not directory.exists(), 'Never overwrite a bundle')
        for parent in directory.parents:
            require(not parent.is_symlink() and not (getattr(parent.lstat(),'st_file_attributes',0) & 0x400), 'Reparse evidence ancestor')
        versions = self.clients()
        self.confirm('BACKUP-AUTH-MVP-COMPLETE', directory)
        engine = self.engine('migrator')
        try:
            with engine.connect().execution_options(isolation_level='REPEATABLE READ') as c, c.begin():
                c.exec_driver_sql('SET TRANSACTION READ ONLY')
                self.stage = 'IDENTITY'; self.identity(c,'migrator')
                size = c.exec_driver_sql('SELECT pg_database_size(current_database())').scalar_one()
                require(shutil.disk_usage(directory.parent).free >= max(100*1024*1024, size*3), 'Insufficient backup space')
                snapshot, acl = self.snapshot(c), self.acl(c)
                exported = c.exec_driver_sql('SELECT pg_export_snapshot()').scalar_one()
                directory.mkdir()
                self.protect_directory(directory)
                archive = directory/ARCHIVE
                self.stage = 'PG_DUMP'
                backup_pgtool(self.config,'pg_dump',['--dbname='+self.config['database'],
                    '--format=custom','--snapshot='+exported,'--file='+str(archive)])
                self.stage = 'ARCHIVE_VERIFY'
                require(archive.is_file() and archive.stat().st_size > 0, 'Empty archive')
                toc = backup_pgtool(self.config,'pg_restore',['--list',str(archive)])
                coverage = self.validate_toc(toc.decode('utf-8'))
                (directory/'archive-toc.txt').write_bytes(toc)
                # Decode every archive data block without persisting plaintext SQL.
                backup_pgtool(self.config,'pg_restore',['--file='+os.devnull,str(archive)])
                require(self.snapshot(c) == snapshot and self.acl(c) == acl, 'Source drift')
            self.stage = 'RECEIPT'
            return write_receipt(directory,'backup',self.plan,
                archive_sha256=policy.file_digest(archive),snapshot=snapshot,acl=acl,coverage=coverage,
                clients=versions,source={k:self.config[k] for k in ('database','database_oid','cluster_identifier','instance_id')},
                revision=self.plan['revision'],full_archive_readback=True,restoration_verified=False)
        finally:
            engine.dispose()

    def rehearse(self, directory):
        raise ValueError('AUTH_MVP_RESTORE_REQUIRES_SEPARATE_APPROVED_PROCEDURE')


def main():
    parser = argparse.ArgumentParser(description='Installed DEV backup preparation; never migrate or restore DEV')
    parser.add_argument('action', choices=('plan','backup','rehearse'))
    parser.add_argument('--config', required=True)
    parser.add_argument('--bundle', required=True)
    parser.add_argument('--auth-mvp', action='store_true', help='Complete current AUTH-MVP source, backup only')
    args = parser.parse_args()
    operation = None
    try:
        require(not args.auth_mvp or args.action != 'rehearse', 'No AUTH-MVP restoration in this workflow')
        operation = (AuthMvpBackup if args.auth_mvp else InstalledDevBackup)(manage.load_config(args.config))
        if args.action == 'plan':
            directory = operation.directory(args.bundle, existing=False)
            print(json.dumps({'plan': operation.plan, 'plan_sha256': digest(operation.plan),
                              'bundle': str(directory), 'execution_performed': False}))
        else:
            receipt = getattr(operation, args.action)(args.bundle)
            print(json.dumps({'stage': receipt['stage'], 'archive_sha256': receipt['archive_sha256']}))
        return 0
    except Exception:
        stage = getattr(operation, 'stage', 'PREPARE')
        if type(stage) is not str or stage not in STAGES:
            stage = 'PREPARE'
        print('INSTALLED_DEV_BACKUP_REFUSED stage=' + stage, file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
