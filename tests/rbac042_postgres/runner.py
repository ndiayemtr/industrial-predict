"""Explicit RBAC042 qualification only. Import/plan never connects or inspects Docker.

No provisioning, Docker start, DEV configuration, environmental DSN or retry.
Approval is an operator-controlled file, not a browser authorization mechanism.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from threading import Barrier
from uuid import UUID

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / 'backend/auth_mvp_migrations/rbac_04_2_02.review.sql'
CAMPAIGN = 'a2822604-a7f6-4855-b7cc-fe3f5bcf8fa8'
CONTAINER_NAME = 'industrial-predict-rbac042-qual-a2822604'
VOLUME = CONTAINER_NAME + '-data'
NETWORK = CONTAINER_NAME + '-net'
IMAGE = 'sha256:7958605b474b3d264a969cb3a123d6aa00ad1e1fe9da8a69984dabb704d93317'
PORT = 55445
PRIVATE = Path('D:/integration/industrial-predict/qualification/rbac042') / CAMPAIGN
LABELS = {'industrial-predict.qualification': 'rbac042', 'industrial-predict.campaign': CAMPAIGN}
HISTORICAL_CONTAINER = '3b9b223b8b9458345774f75663c822bf9ce74ca348d601ab4c3806c4f41a1cd4'
RUNTIME_FILES = {'ca.crt', 'server.crt', 'server.key', 'cluster-admin.secret', 'pg_hba.conf'}
START_COMMAND = (
    'install -d -o postgres -g postgres -m 700 /run/rbac042-tls; '
    'install -o postgres -g postgres -m 600 /run/rbac042-input/server.key /run/rbac042-tls/server.key; '
    'install -o postgres -g postgres -m 644 /run/rbac042-input/server.crt /run/rbac042-tls/server.crt; '
    'exec /usr/local/bin/docker-entrypoint.sh postgres '
    '-c port=55445 -c cluster_name=industrial-predict-rbac042-qual-a2822604 '
    '-c ssl=on -c ssl_cert_file=/run/rbac042-tls/server.crt '
    '-c ssl_key_file=/run/rbac042-tls/server.key -c ssl_ca_file=/run/rbac042-input/ca.crt '
    '-c hba_file=/run/rbac042-input/pg_hba.conf -c ssl_min_protocol_version=TLSv1.2 '
    '-c password_encryption=scram-sha-256 -c listen_addresses=*'
)
FORBIDDEN_CLUSTERS = {'7697614558579179559', '7673083456081215526'}
SCENARIOS = (
    'grant_revoke_noop', 'role_ceilings_and_protected_rights', 'app_acl_denials',
    'same_etag_two_transactions', 'actor_logout_or_authority_loss_during_wait',
    'target_login_against_revocation', 'audit_failure_rollback',
    'revocation_failure_rollback', 'commit_failure_and_uncertain_commit',
)


def code_fingerprint():
    return fingerprint({name: digest(Path(__file__).with_name(name).read_bytes())
                        for name in ('runner.py', 'bootstrap.py', 'scenarios.py')})


def require(condition):
    if not condition:
        raise ValueError('RBAC042_QUALIFICATION_REFUSED')


def digest(value):
    return hashlib.sha256(value).hexdigest()


def fingerprint(value):
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def validate(manifest):
    required = {'campaign', 'container_id', 'volume', 'host', 'port', 'database',
                'database_oid', 'cluster_identifier', 'cluster_name', 'ca_file',
                'ca_sha256', 'bootstrap_file', 'bootstrap_sha256', 'review_sha256',
                'migrator_password_file', 'app_password_file', 'synthetic_only', 'executor_sha256',
                'container_name', 'image_id', 'network', 'network_id', 'volume_created_at',
                'identity_attested', 'runtime_files_sha256'}
    require(type(manifest) is dict and set(manifest) == required)
    m = manifest
    require(m['campaign'] == CAMPAIGN)
    require(m['container_name'] == CONTAINER_NAME and m['volume'] == VOLUME)
    require(m['image_id'] == IMAGE and m['network'] == NETWORK)
    require(type(m['container_id']) is str and re.fullmatch('[0-9a-f]{64}', m['container_id'])
            and m['container_id'] not in (HISTORICAL_CONTAINER, '0'*64))
    require(type(m['network_id']) is str and re.fullmatch('[0-9a-f]{64}', m['network_id'])
            and m['network_id'] != '0'*64)
    require(type(m['volume_created_at']) is str and len(m['volume_created_at']) > 0)
    require(m['host'] == '127.0.0.1' and type(m['port']) is int and m['port'] == PORT)
    require(m['database'] == 'rbac042_' + UUID(CAMPAIGN).hex)
    require(m['cluster_name'] == CONTAINER_NAME and m['synthetic_only'] is True)
    require(type(m['identity_attested']) is bool)
    if m['identity_attested']:
        require(type(m['database_oid']) is int and m['database_oid'] > 0 and m['database_oid'] != 16384)
        require(type(m['cluster_identifier']) is str and re.fullmatch(r'[1-9][0-9]{0,19}', m['cluster_identifier'])
                and m['cluster_identifier'] not in FORBIDDEN_CLUSTERS)
    else:
        # A stopped, uninitialized cluster has no measured SQL identity. Plan only.
        require(m['database_oid'] is None and m['cluster_identifier'] is None)
    require(type(m['runtime_files_sha256']) is dict and set(m['runtime_files_sha256']) == RUNTIME_FILES)
    require(all(type(h) is str and re.fullmatch('[0-9a-f]{64}', h) for h in m['runtime_files_sha256'].values()))
    for field in ('ca_sha256', 'bootstrap_sha256', 'review_sha256'):
        require(type(m[field]) is str and re.fullmatch('[0-9a-f]{64}', m[field]))
    expected_paths = {'ca_file': PRIVATE/'runtime/ca.crt', 'bootstrap_file': PRIVATE/'source.sql',
                      'migrator_password_file': PRIVATE/'ui47_migrator.secret',
                      'app_password_file': PRIVATE/'ui47_app.secret'}
    for field, expected in expected_paths.items():
        path = Path(m[field])
        require(path.is_absolute() and path == expected)
        require(all(not parent.is_symlink() and not parent.is_junction() for parent in (path, *path.parents)))
    require(m['migrator_password_file'] != m['app_password_file'])
    require(m['executor_sha256'] == code_fingerprint())
    return m


def plan(manifest):
    validate(manifest)
    return {'manifest_sha256': fingerprint(manifest), 'connection_attempted': False,
            'execution_authorized': False, 'scenarios': SCENARIOS,
            'phases': ['bootstrap', 'install', 'smoke', 'scenarios'],
            'missing_prerequisites': ['independent live identity attestation',
                'reviewed synthetic AUTH-MVP/RBAC03 source bootstrap',
                'separate approval for each phase', 'separate start/initialization authorization',
                'measured database OID and cluster system identifier', 'installed synthetic roles and verified TLS'],
            'identity_attested': manifest['identity_attested'],
            'cleanup': 'Separate approval only; no automatic resource deletion; never access historical volumes.'}


def admit(manifest, approval, phase, now=None):
    validate(manifest)
    require(manifest['identity_attested'] is True)
    require(phase in ('bootstrap', 'install', 'smoke', 'scenarios'))
    require(type(approval) is dict and set(approval) == {'manifest_sha256', 'phase', 'expires_at', 'confirmed'})
    require(approval['manifest_sha256'] == fingerprint(manifest) and approval['phase'] == phase
            and approval['confirmed'] is True)
    expiry = datetime.fromisoformat(approval['expires_at'])
    now = now or datetime.now(timezone.utc)
    require(expiry.tzinfo is not None and 0 < (expiry - now).total_seconds() <= 900)
    require(not any(key.upper().startswith('PG') for key in os.environ))


def docker_json(arguments, fmt):
    result = subprocess.run(['docker', *arguments, '--format', fmt], check=True,
                            capture_output=True, text=True, timeout=10)
    return json.loads(result.stdout)


def approved_bind_source(value):
    # Docker Desktop may expose the same Windows bind using its explicit VM path.
    expected = str(PRIVATE/'runtime').replace('\\', '/').lower()
    actual = value.replace('\\', '/').lower()
    return actual in (expected, '/run/desktop/mnt/host/d/' + expected[3:], '/host_mnt/d/' + expected[3:])


def attest_resources(manifest, *, running=True):
    validate(manifest)
    m = manifest
    fmt = ('{"id":{{json .Id}},"name":{{json .Name}},"image":{{json .Image}},'
           '"running":{{json .State.Running}},"status":{{json .State.Status}},'
           '"labels":{{json .Config.Labels}},"entrypoint":{{json .Config.Entrypoint}},'
           '"command":{{json .Config.Cmd}},"host":{{json .HostConfig}},'
           '"networks":{{json .NetworkSettings.Networks}},"mounts":{{json .Mounts}}}')
    value = docker_json(['inspect', m['container_id']], fmt)
    require(value['id'] == m['container_id'] and value['name'] == '/'+CONTAINER_NAME
            and value['image'] == IMAGE and value['running'] is running)
    require(value['status'] == ('running' if running else 'created'))
    require(value['labels'] == LABELS and value['entrypoint'] == ['/bin/sh']
            and value['command'] == ['-ceu', START_COMMAND])
    host = value['host']
    require(host['NetworkMode'] == NETWORK and not host['Privileged'] and not host.get('CapAdd')
            and not host.get('Devices') and not host.get('PidMode') and not host.get('UTSMode')
            and host.get('IpcMode') == 'private' and not host.get('VolumesFrom')
            and not host.get('Links') and host['RestartPolicy']['Name'] == 'no'
            and host['Memory'] == 1073741824 and host['NanoCpus'] == 2000000000)
    require(host['PortBindings'] == {'55445/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '55445'}]})
    require(set(value['networks']) == {NETWORK})
    require(value['networks'][NETWORK]['NetworkID'] in ({m['network_id']} if running else {'', m['network_id']}))
    require(len(value['mounts']) == 2)
    mounts = {item['Destination']: item for item in value['mounts']}
    require(set(mounts) == {'/var/lib/postgresql/data', '/run/rbac042-input'})
    data = mounts['/var/lib/postgresql/data']; private = mounts['/run/rbac042-input']
    require(data['Type'] == 'volume' and data['Name'] == VOLUME and data['RW'] is True)
    require(private['Type'] == 'bind' and private['RW'] is False and approved_bind_source(private['Source']))
    network = docker_json(['network', 'inspect', m['network_id']], '{{json .}}')
    require(network['Id'] == m['network_id'] and network['Name'] == NETWORK
            and network['Driver'] == 'bridge' and network['Internal'] is True
            and network['Labels'] == LABELS
            and network.get('Options') == {'com.docker.network.enable_ipv4': 'true', 'com.docker.network.enable_ipv6': 'false'}
            and network['EnableIPv4'] is True and network['EnableIPv6'] is False
            and network['Attachable'] is False and network['Ingress'] is False and network['Scope'] == 'local')
    require(set(network.get('Containers') or {}) == ({m['container_id']} if running else set()))
    volume = docker_json(['volume', 'inspect', VOLUME], '{{json .}}')
    require(volume['Name'] == VOLUME and volume['Driver'] == 'local' and volume['Scope'] == 'local'
            and volume['CreatedAt'] == m['volume_created_at'] and volume['Labels'] == LABELS
            and not volume.get('Options'))
    return {'container_id': value['id'], 'status': value['status'], 'network_id': network['Id'],
            'volume_created_at': volume['CreatedAt'], 'isolation_verified': True}


def verify_runtime_files(manifest):
    directory = PRIVATE/'runtime'
    require({p.name for p in directory.iterdir()} == RUNTIME_FILES)
    for name, expected in manifest['runtime_files_sha256'].items():
        path = directory/name
        require(not path.is_symlink() and not path.is_junction() and path.is_file())
        require(digest(path.read_bytes()) == expected)


def verify_files(manifest):
    for filename, expected in ((manifest['ca_file'], manifest['ca_sha256']),
                               (manifest['bootstrap_file'], manifest['bootstrap_sha256']),
                               (REVIEW, manifest['review_sha256'])):
        require(digest(Path(filename).read_bytes()) == expected)
    require(Path(str(REVIEW) + '.sha256').read_text().split()[0] == manifest['review_sha256'])
    from app import permissions_management_activation as contract
    require(contract.review_sql() == REVIEW.read_text(encoding='utf-8'))
    from rbac042_postgres.bootstrap import render
    require(render() == Path(manifest['bootstrap_file']).read_text(encoding='utf-8'))


def check_identity(connection, manifest, role):
    from sqlalchemy import text
    row = connection.execute(text('''SELECT current_database() AS db, current_user AS role,
        (SELECT oid FROM pg_database WHERE datname=current_database()) AS oid,
        current_setting('cluster_name') AS cluster,
        inet_server_port() AS port,
        (SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()) AS tls''')).mappings().one()
    # pg_control_system can require an explicit read-only qualification grant.
    system = connection.execute(text('SELECT system_identifier::text FROM pg_control_system()')).scalar_one()
    require(row['db'] == manifest['database'] and row['role'] == role
            and row['oid'] == manifest['database_oid'] and row['cluster'] == manifest['cluster_name']
            and row['port'] == manifest['port'] and row['tls'] is True
            and system == manifest['cluster_identifier'])


@contextmanager
def connection(manifest, approval, phase, role):
    # ALL admission checks precede engine creation and credential access.
    admit(manifest, approval, phase)
    require(role in ('ui47_migrator', 'ui47_app'))
    verify_files(manifest)
    attest_resources(manifest)
    verify_runtime_files(manifest)
    from sqlalchemy import create_engine, URL
    from sqlalchemy.pool import NullPool
    key = 'migrator_password_file' if role == 'ui47_migrator' else 'app_password_file'
    password = Path(manifest[key]).read_text().strip()
    require(len(password) >= 32)
    engine = create_engine(URL.create('postgresql+psycopg', username=role, password=password,
        host=manifest['host'], port=manifest['port'], database=manifest['database']),
        hide_parameters=True, poolclass=NullPool,
        connect_args={'sslmode': 'verify-full', 'sslrootcert': manifest['ca_file'],
                      'gssencmode': 'disable', 'connect_timeout': 3,
                      'options': '-c search_path=public -c timezone=UTC -c lock_timeout=5000 -c statement_timeout=15000'})
    try:
        with engine.connect() as conn:
            check_identity(conn, manifest, role)
            conn.rollback()
            yield conn
    finally:
        engine.dispose()


def execute(manifest, approval, phase):
    from sqlalchemy import text
    from app import permissions_management_activation as contract
    admit(manifest, approval, phase)
    if phase == 'scenarios':
        # Check installed storage first, independently of scenario mutations.
        with connection(manifest, approval, phase, 'ui47_migrator') as conn:
            contract.qualify(conn)
        from rbac042_postgres.scenarios import run
        return run(manifest, approval)
    with connection(manifest, approval, phase, 'ui47_migrator') as conn:
        with conn.begin():
            if phase == 'bootstrap':
                # Entire campaign database must be disposable, fresh and empty.
                require(not conn.execute(text("SELECT tablename FROM pg_tables WHERE schemaname='public'")).all())
                conn.exec_driver_sql(Path(manifest['bootstrap_file']).read_text(encoding='utf-8'),
                                     execution_options={'no_parameters': True})
                contract.check_source(conn)
            elif phase == 'install':
                contract.check_source(conn)
                for sql in (contract.storage_sql(), contract.writer_sql()):
                    conn.exec_driver_sql(sql, execution_options={'no_parameters': True})
                conn.execute(text('UPDATE public.alembic_version SET version_num=:target WHERE version_num=:source'),
                             {'target': contract.REVISION, 'source': contract.SOURCE_REVISION})
                contract.qualify(conn)
            else:
                contract.qualify(conn)
    # A successful installation is not a passed scenario campaign.
    return {'phase': phase, 'committed': True, 'scenario_campaign_passed': False}


def concurrent_pair(first, second):
    """Callbacks MUST each own a separate admitted connection/transaction.

    Start barrier is bounded; SQL statement/lock timeouts bound database waits.
    Exceptions propagate; this helper never retries or classifies a lost commit.
    """
    barrier = Barrier(2, timeout=5)
    def run(callback):
        barrier.wait()
        return callback()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run, callback) for callback in (first, second)]
        return tuple(f.result(timeout=35) for f in futures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--phase', choices=('bootstrap', 'install', 'smoke', 'scenarios'))
    parser.add_argument('--approval', type=Path)
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
        if args.phase is None:
            print(json.dumps(plan(manifest), ensure_ascii=True))
            return
        require(args.approval is not None)
        approval = json.loads(args.approval.read_text(encoding='utf-8'))
        admit(manifest, approval, args.phase)
        require(input('Type EXECUTE ' + fingerprint(manifest) + ': ') == 'EXECUTE ' + fingerprint(manifest))
        print(json.dumps(execute(manifest, approval, args.phase)))
    except Exception:
        # Driver/SQL/file exceptions may contain private details; no traceback.
        raise SystemExit('RBAC042_QUALIFICATION_STOPPED_NO_RETRY') from None


if __name__ == '__main__':
    main()
