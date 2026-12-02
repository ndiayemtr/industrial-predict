"""Offline only: refuse every network attempt and Docker invocation."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import socket
import subprocess
import threading
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

import pytest
from rbac042_postgres import runner
from rbac042_postgres.bootstrap import render

NOW = datetime(2026, 11, 29, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def no_io(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError('LIVE_IO_FORBIDDEN')
    monkeypatch.setattr(socket, 'create_connection', forbidden)
    monkeypatch.setattr(socket.socket, 'connect', forbidden)
    monkeypatch.setattr(subprocess, 'run', forbidden)
    import sqlalchemy
    monkeypatch.setattr(sqlalchemy, 'create_engine', forbidden)
    for key in list(runner.os.environ):
        if key.upper().startswith('PG'):
            monkeypatch.delenv(key)


@pytest.fixture
def manifest(tmp_path):
    return dict(campaign=runner.CAMPAIGN, container_id='b'*64, volume=runner.VOLUME,
        container_name=runner.CONTAINER_NAME, image_id=runner.IMAGE, network=runner.NETWORK, network_id='c'*64,
        volume_created_at='2026-12-01T14:00:00Z', identity_attested=True,
        runtime_files_sha256={name:'a'*64 for name in runner.RUNTIME_FILES},
        host='127.0.0.1', port=runner.PORT, database='rbac042_'+UUID(runner.CAMPAIGN).hex, database_oid=4242,
        cluster_identifier='123456789', cluster_name=runner.CONTAINER_NAME,
        ca_file=str(runner.PRIVATE/'runtime/ca.crt'), ca_sha256='a'*64, bootstrap_file=str(runner.PRIVATE/'source.sql'),
        bootstrap_sha256='b'*64, review_sha256='c'*64, migrator_password_file=str(runner.PRIVATE/'ui47_migrator.secret'),
        app_password_file=str(runner.PRIVATE/'ui47_app.secret'), synthetic_only=True, executor_sha256=runner.code_fingerprint())


def approval(manifest, phase='install'):
    return dict(manifest_sha256=runner.fingerprint(manifest), phase=phase,
                expires_at=(NOW+timedelta(minutes=5)).isoformat(), confirmed=True)


def test_plan_never_connects(manifest):
    plan = runner.plan(manifest)
    assert plan['connection_attempted'] is False and plan['execution_authorized'] is False
    assert len(plan['scenarios']) == 9


@pytest.mark.parametrize('field,value', [
    ('port',5434),('port',5433),('port',55432),('port',55444),('port',55443),('port',55446),('port',True),
    ('host','localhost'),('host','192.0.2.1'),('database','industrial_predict_dev'),
    ('cluster_identifier','7697614558579179559'),('database_oid',16384),
    ('container_id',runner.HISTORICAL_CONTAINER),('image_id','postgres:17.10'),
    ('network','industrial-predict-ui47_default'),('network_id','0'*64),('container_name','industrial-predict-postgres-ui47'),
    ('cluster_name','industrial-predict-b2b-qual-4h3'),('synthetic_only',False),('container_id','0'*64),('volume','industrial-predict-postgres-ui47-data'),
    ('executor_sha256','0'*64),('campaign',str(UUID(int=0))),
])
def test_destination_refusals(manifest,field,value):
    manifest[field]=value
    with pytest.raises(ValueError): runner.plan(manifest)


def test_missing_and_extra_fields(manifest):
    with pytest.raises(ValueError): runner.plan({})
    with pytest.raises(ValueError): runner.plan({**manifest, 'dsn':'forbidden'})


@pytest.mark.parametrize('change', ['missing','expired','future','phase','hash','confirmed'])
def test_approval_refusals_before_engine(manifest,change):
    a=approval(manifest)
    if change=='missing': a={}
    elif change=='expired': a['expires_at']=(NOW-timedelta(seconds=1)).isoformat()
    elif change=='future': a['expires_at']=(NOW+timedelta(hours=1)).isoformat()
    elif change=='phase': a['phase']='bootstrap'
    elif change=='hash': a['manifest_sha256']='0'*64
    else: a['confirmed']=False
    with pytest.raises(ValueError): runner.admit(manifest,a,'install',NOW)


def test_valid_approval_and_environment_refusal(manifest,monkeypatch):
    runner.admit(manifest,approval(manifest),'install',NOW)
    monkeypatch.setenv('PGSERVICE','dev')
    with pytest.raises(ValueError): runner.admit(manifest,approval(manifest),'install',NOW)


def test_connection_cannot_reach_docker_without_approval(manifest):
    with pytest.raises(ValueError):
        with runner.connection(manifest,{},'install','ui47_migrator'): pass


@pytest.mark.parametrize('changed', [None, 'role', 'db', 'oid', 'cluster', 'port', 'tls', 'system'])
def test_live_sql_identity_is_exact_before_mutation(manifest, changed):
    row=dict(db=manifest['database'], role='ui47_app', oid=manifest['database_oid'],
             cluster=manifest['cluster_name'], port=runner.PORT, tls=True)
    system=manifest['cluster_identifier']
    if changed=='system': system='7697614558579179559'
    elif changed is not None: row[changed]=None
    conn=Mock()
    conn.execute.side_effect=[SimpleNamespace(mappings=lambda: SimpleNamespace(one=lambda: row)),
                              SimpleNamespace(scalar_one=lambda: system)]
    if changed is None: runner.check_identity(conn,manifest,'ui47_app')
    else:
        with pytest.raises(ValueError): runner.check_identity(conn,manifest,'ui47_app')
    assert all(str(call.args[0]).startswith('SELECT') for call in conn.execute.call_args_list)


def resource_payloads(manifest, running=True):
    return [dict(id=manifest['container_id'], name='/'+runner.CONTAINER_NAME, image=runner.IMAGE,
        running=running, status='running' if running else 'created', labels=runner.LABELS.copy(),
        entrypoint=['/bin/sh'], command=['-ceu',runner.START_COMMAND],
        host=dict(NetworkMode=runner.NETWORK,Privileged=False,CapAdd=None,Devices=[],PidMode='',UTSMode='',IpcMode='private',
            VolumesFrom=None,Links=None,RestartPolicy=dict(Name='no'),Memory=1073741824,NanoCpus=2000000000,
            PortBindings={'55445/tcp':[dict(HostIp='127.0.0.1',HostPort='55445')]}),
        networks={runner.NETWORK:dict(NetworkID=manifest['network_id'])},
        mounts=[dict(Type='volume',Name=runner.VOLUME,Destination='/var/lib/postgresql/data',RW=True),
                dict(Type='bind',Source=str(runner.PRIVATE/'runtime'),Destination='/run/rbac042-input',RW=False)]),
        dict(Id=manifest['network_id'],Name=runner.NETWORK,Driver='bridge',Internal=True,Labels=runner.LABELS.copy(),
             Options={'com.docker.network.enable_ipv4':'true','com.docker.network.enable_ipv6':'false'},
             EnableIPv4=True,EnableIPv6=False,Attachable=False,Ingress=False,Scope='local',Containers={manifest['container_id']: {}} if running else {}),
        dict(Name=runner.VOLUME,Driver='local',Scope='local',CreatedAt=manifest['volume_created_at'],
             Labels=runner.LABELS.copy(),Options=None)]


@pytest.mark.parametrize('running',[True,False])
def test_exact_resources_attested_without_sql(manifest,monkeypatch,running):
    values=iter(resource_payloads(manifest,running))
    monkeypatch.setattr(subprocess,'run',lambda *a,**k: SimpleNamespace(stdout=json.dumps(next(values))))
    assert runner.attest_resources(manifest,running=running)['isolation_verified']


@pytest.mark.parametrize('change', ['image','id','name','running','command','network','network_id','public_binding',
    'extra_binding','privileged','host_pid','restart','memory','extra_mount','historical_mount','writable_bind',
    'foreign_bind','labels','network_options','external_network','network_peer','volume_options','volume_created','historical_network'])
def test_resource_substitution_refused(manifest,monkeypatch,change):
    values=resource_payloads(manifest); c,n,v=values
    if change=='image':c['image']='postgres:17'
    elif change=='id':c['id']=runner.HISTORICAL_CONTAINER
    elif change=='name':c['name']='/industrial-predict-postgres-ui47'
    elif change=='running':c['running']=False
    elif change=='command':c['command']=['postgres']
    elif change=='network':c['host']['NetworkMode']='none'
    elif change=='network_id':c['networks'][runner.NETWORK]['NetworkID']='d'*64
    elif change=='public_binding':c['host']['PortBindings']['55445/tcp'][0]['HostIp']='0.0.0.0'
    elif change=='extra_binding':c['host']['PortBindings']['5432/tcp']=[]
    elif change=='privileged':c['host']['Privileged']=True
    elif change=='host_pid':c['host']['PidMode']='host'
    elif change=='restart':c['host']['RestartPolicy']['Name']='always'
    elif change=='memory':c['host']['Memory']=0
    elif change=='extra_mount':c['mounts'].append(dict(Destination='/extra'))
    elif change=='historical_mount':c['mounts'][0]['Name']='industrial-predict-b2b-deploy-qual-4h3-20261114-data'
    elif change=='writable_bind':c['mounts'][1]['RW']=True
    elif change=='foreign_bind':c['mounts'][1]['Source']='D:/integration/industrial-predict/development'
    elif change=='labels':c['labels']={}
    elif change=='network_options':n['Options']['com.docker.network.bridge.name']='DEV'
    elif change=='external_network':n['Internal']=False
    elif change=='network_peer':n['Containers']['foreign']={}
    elif change=='volume_options':v['Options']={'device':'/historical'}
    elif change=='volume_created':v['CreatedAt']='other'
    elif change=='historical_network':n['Id']='d'*64
    values=iter(values)
    monkeypatch.setattr(subprocess,'run',lambda *a,**k: SimpleNamespace(stdout=json.dumps(next(values))))
    with pytest.raises(ValueError):runner.attest_resources(manifest)


def test_unattested_plan_never_admits_sql(manifest):
    manifest.update(identity_attested=False,database_oid=None,cluster_identifier=None)
    assert runner.plan(manifest)['identity_attested'] is False
    with pytest.raises(ValueError):
        with runner.connection(manifest,approval(manifest),'install','ui47_migrator'):pass


def test_preparation_cannot_carry_fabricated_sql_identity(manifest):
    manifest['identity_attested']=False
    with pytest.raises(ValueError):runner.plan(manifest)


@pytest.mark.parametrize('field',['ca_file','bootstrap_file','app_password_file','migrator_password_file'])
def test_private_file_substitution_refused(manifest,field,tmp_path):
    manifest[field]=str(tmp_path/'substituted')
    with pytest.raises(ValueError):runner.plan(manifest)


def test_local_fixture_links_match_writer_without_database():
    from contextlib import nullcontext
    from argon2 import extract_parameters,Type
    from rbac042_postgres.scenarios import seed
    captured=[]; counters={}
    class Owner:
        def begin(self):return nullcontext()
        def execute(self,statement):
            if str(statement).startswith('SELECT clock_timestamp()'):
                return SimpleNamespace(scalar_one=lambda: NOW)
            name=statement.table.name
            counters[name]=counters.get(name,0)+1
            captured.append((name,statement.compile().params))
            return SimpleNamespace(scalar_one=lambda: counters[name])
    seed(Owner())
    identities=[v for t,v in captured if t=='external_identities']
    credentials=[v for t,v in captured if t=='local_credentials']
    sessions=[v for t,v in captured if t=='application_sessions']
    assert len(identities)==len(credentials)==len(sessions)==3
    for identity,credential,session in zip(identities,credentials,sessions):
        assert identity['issuer']=='urn:industrial-predict:local-password:v1'
        assert identity['subject']==str(credential['credential_id'])
        assert identity['user_id']==credential['user_id']==session['user_id']
        assert credential['external_identity_id']==session['external_identity_id']
        profile=extract_parameters(credential['password_hash'])
        assert profile.type is Type.ID and profile.memory_cost==19456 and profile.time_cost==2
        assert credential['email'].endswith('@rbac042.synthetic.invalid')


def test_bootstrap_is_synthetic_source_not_target():
    sql=render()
    assert sql.count('CREATE TABLE') == 11
    assert 'inv_0001_company_invitations' in sql and 'permissions:manage' not in sql
    assert 'industrial_predict_dev' not in sql and 'CREATE ROLE' not in sql
    assert 'CREATE DATABASE' not in sql and 'COMMIT' not in sql
    assert 'auth_mvp_identifier_immutable' in sql and 'GRANT USAGE ON SEQUENCE' in sql
    assert sql==render()


def test_pair_uses_two_threads_and_never_retries():
    ids=runner.concurrent_pair(threading.get_ident,threading.get_ident)
    assert ids[0] != ids[1]
    calls=[]
    def fail():
        calls.append(1)
        raise RuntimeError('unknown commit outcome')
    with pytest.raises(RuntimeError): runner.concurrent_pair(fail,lambda: None)
    assert calls==[1]


def test_preview_is_separate_and_connections_are_blocked():
    root=Path(__file__).resolve().parents[2]
    config=json.loads((root/'frontend/angular.json').read_text())
    preview=config['projects']['industrial-predict-ui']['architect']['build']['configurations']['rbac042-preview']
    assert preview['outputPath']=='dist/rbac042-preview' and preview['assets']==[]
    assert preview['index']['output']=='index.html'
    assert "connect-src 'none'" in (root/'frontend/src/index.rbac042-preview.html').read_text(encoding='utf-8')
    main=(root/'frontend/src/main.rbac042-preview.ts').read_text(encoding='utf-8')
    assert 'provideHttpClient' not in main and 'appConfig' not in main
