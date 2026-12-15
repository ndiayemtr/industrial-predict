"""Three local operator commands around the existing qualified DEV. No provisioning.

PowerShell wrappers live at the repository root. This helper reuses the existing
inventory, Docker/volume checks, PostgreSQL identity and HTTPS launcher unchanged.
"""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = Path('D:/integration/industrial-predict/development')
LAUNCHER = PRIVATE / 'p101-second-case-20261207T132717Z/serve-second-case.py'
BUILD = ROOT / 'frontend/dist/industrial-predict-ui-local-auth/browser'
LOGS = ROOT / 'frontend/dist/dev-runtime'
ORIGIN = 'https://127.0.0.1:4443'
HEALTH = ('/health', '/api/v1/auth/local/readiness', '/api/v1/platform/readiness')
sys.path[:0] = [str(ROOT/'backend'), str(ROOT/'infra/development')]


def run(args, timeout=15):
    return subprocess.run(args, capture_output=True, text=True, encoding='utf-8',
                          errors='replace', timeout=timeout)


def powershell(script, capture=True):
    env = dict(os.environ, IP_DEV_LAUNCHER=str(LAUNCHER), IP_DEV_PYTHON=sys.executable,
               IP_DEV_LOGS=str(LOGS), IP_DEV_ROOT=str(ROOT))
    command = ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script]
    if capture:
        result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8',
                                errors='replace', timeout=25, env=env)
    else:
        # Detached children must not inherit a captured pipe: its EOF may remain
        # open after PowerShell exits. Reuse the existing hidden launcher, with
        # control output sent to a file rather than subprocess.communicate().
        LOGS.mkdir(parents=True, exist_ok=True)
        with (LOGS/'control.stderr.log').open('ab') as errors:
            result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=errors, timeout=25, env=env)
    if result.returncode:
        raise RuntimeError('Contrôle des processus Windows impossible ; aucune action effectuée.')
    return json.loads(result.stdout.lstrip('\ufeff').strip()) if capture else True


def processes():
    return powershell("""
    $ErrorActionPreference='Stop'
    $OutputEncoding=[Console]::OutputEncoding=[Text.UTF8Encoding]::new()
    $listeners=@(Get-NetTCPConnection -State Listen -LocalPort 4443 -ErrorAction SilentlyContinue |
        Select-Object LocalAddress,OwningProcess)
    $workers=@(Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" |
        Where-Object { $_.CommandLine -and $_.CommandLine.Replace('\\','/').ToLowerInvariant().Contains($env:IP_DEV_LAUNCHER.Replace('\\','/').ToLowerInvariant()) } |
        Select-Object ProcessId,ParentProcessId,ExecutablePath,CommandLine,CreationDate)
    ConvertTo-Json -Depth 4 -Compress -InputObject @{listeners=$listeners;workers=$workers}
    """)


def owned(worker):
    allowed = {str(Path(sys.executable).resolve()).casefold(),
               str(Path(getattr(sys, '_base_executable', sys.executable)).resolve()).casefold()}
    return (worker.get('ExecutablePath') or '').casefold() in allowed and str(LAUNCHER).replace('\\','/').casefold() in worker['CommandLine'].replace('\\','/').casefold()


def validate_processes(state):
    if any(not owned(p) for p in state['workers']):
        raise RuntimeError('Un processus utilise le lanceur DEV avec un Python inattendu ; arrêt manuel requis.')
    ids = {p['ProcessId'] for p in state['workers']}
    if any(p['LocalAddress'] != '127.0.0.1' or p['OwningProcess'] not in ids for p in state['listeners']):
        raise RuntimeError('Port 4443 occupé par un autre processus : aucun processus ne sera arrêté.')


def configuration():
    import manage
    if ROOT != Path('D:/projets/industrial-predict').resolve():
        raise RuntimeError('Ces commandes sont réservées au worktree DEV D:\\projets\\industrial-predict ; aucun autre worktree ne sera piloté.')
    config = manage.load_config(PRIVATE/'config.json')
    settings = manage.load_local_auth_settings(config)
    if settings['origin'] != ORIGIN or not LAUNCHER.is_file():
        raise RuntimeError('Lanceur HTTPS DEV existant absent ou destination inattendue.')
    return config


def docker_ready():
    try:
        result = run(['docker', 'info', '--format', '{{.ServerVersion}}'], timeout=8)
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def ensure_docker():
    if docker_ready():
        return
    desktop = Path(os.environ.get('ProgramFiles', 'C:/Program Files'))/'Docker/Docker/Docker Desktop.exe'
    if not desktop.is_file():
        raise RuntimeError('Docker indisponible. Ouvrez Docker Desktop puis relancez start-dev.ps1.')
    print('Docker démarre ; attente du moteur existant…', flush=True)
    # Do not open another Desktop instance if it is already initializing.
    powershell("""
    $ErrorActionPreference='Stop'
    if (-not (Get-Process -Name 'Docker Desktop' -ErrorAction SilentlyContinue)) {
        Start-Process -FilePath (Join-Path $env:ProgramFiles 'Docker\\Docker\\Docker Desktop.exe') -WindowStyle Hidden
    }
    ConvertTo-Json -InputObject $true
    """, capture=False)
    deadline = time.monotonic()+120
    while time.monotonic() < deadline:
        if docker_ready():
            return
        time.sleep(2)
    raise RuntimeError('Docker reste indisponible. Terminez son démarrage dans Docker Desktop, puis relancez la commande.')


def container(config):
    import manage
    # Reuse the installed container/project/binding and volume creation identity.
    # No compose up, pull, creation, recreation, down or volume operation.
    manage.verify_container(config)
    manage.verify_volume(config)
    result = run(['docker', 'inspect', '--format', '{{json .State}}', config['container']])
    if result.returncode:
        raise RuntimeError('Conteneur PostgreSQL DEV existant inaccessible ; aucune création automatique.')
    return json.loads(result.stdout)


def database(config):
    import auth_mvp
    engine = auth_mvp.engine(config, 'app')
    try:
        with engine.connect() as connection, connection.begin():
            connection.exec_driver_sql('SET TRANSACTION READ ONLY')
            auth_mvp.identity(connection, config, 'app', revision='rbac_042_permissions')
    finally:
        engine.dispose()


def published():
    raw = (BUILD/'index.html').read_bytes()
    match = re.search(rb'src="(main-[A-Za-z0-9]+\.js)"', raw)
    if not match:
        raise RuntimeError('Index Angular publié absent ou invalide ; aucun build automatique.')
    main = match[1].decode('ascii')
    return {'name': main, 'sha256': sha256((BUILD/main).read_bytes()).hexdigest(),
            'index_sha256': sha256(raw).hexdigest()}


def get(config, path):
    ca = Path(config['b2b_transport']['sslrootcert'])
    if sha256(ca.read_bytes()).hexdigest().lower() != config['b2b_transport']['ca_sha256'].lower():
        raise RuntimeError('Empreinte CA DEV inattendue ; aucun contournement TLS.')
    request = urllib.request.Request(ORIGIN+path, headers={'Cache-Control': 'no-cache', 'Origin': ORIGIN})
    try:
        with urllib.request.urlopen(request, context=ssl.create_default_context(cafile=str(ca)), timeout=25) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def web(config, bundle):
    codes = {path: get(config, path)[0] for path in HEALTH}
    index_code, raw_index = get(config, '/connexion')
    main_code, raw_main = get(config, '/'+bundle['name'])
    matches = (index_code == main_code == 200 and sha256(raw_index).hexdigest() == bundle['index_sha256']
               and sha256(raw_main).hexdigest() == bundle['sha256'])
    return {'http': codes, 'bundle_matches': matches,
            'ready': all(code == 200 for code in codes.values()) and matches}


def status(config):
    state = {'ready': False, 'docker': docker_ready(), 'database': False, 'container': None,
             'api_pid': None, 'bundle': published(), 'web': None, 'errors': []}
    if state['docker']:
        try:
            info = container(config)
            state['container'] = {'running': info['Running'], 'health': info.get('Health', {}).get('Status', 'inconnu')}
            if info['Running'] and state['container']['health'] == 'healthy':
                database(config)
                state['database'] = True
        except Exception as error:
            state['errors'].append('PostgreSQL/inventaire/TLS non qualifié : '+type(error).__name__)
    try:
        state_process = processes()
        validate_processes(state_process)
        if state_process['listeners']:
            state['api_pid'] = state_process['listeners'][0]['OwningProcess']
            state['web'] = web(config, state['bundle'])
    except Exception as error:
        state['errors'].append('Runtime HTTPS non qualifié : '+(str(error) if isinstance(error, RuntimeError) else type(error).__name__))
    state['ready'] = bool(state['docker'] and state['database'] and state['api_pid'] and state['web'] and state['web']['ready'] and not state['errors'])
    return state


def display(state):
    print('DEV : '+('PRÊT' if state['ready'] else 'INDISPONIBLE / PARTIEL'))
    print('Docker : '+('disponible' if state['docker'] else 'indisponible'))
    print('PostgreSQL DEV : '+('sain, identité et TLS vérifiés' if state['database'] else 'arrêté ou non qualifié'))
    print('FastAPI HTTPS : '+('PID '+str(state['api_pid']) if state['api_pid'] else 'arrêté'))
    if state['web']:
        for path, code in state['web']['http'].items():
            print(f'  {path} : HTTP {code}')
        print('  Bundle servi conforme : '+('oui' if state['web']['bundle_matches'] else 'NON'))
    print('Bundle publié : '+state['bundle']['name'])
    print('SHA-256 : '+state['bundle']['sha256'])
    print('Connexion : '+ORIGIN+'/connexion')
    print('Recette AN-01 : '+ORIGIN+'/analytics?company_id=2')
    print('Journaux : '+str(LOGS))
    for error in state['errors']:
        print(error)


@contextmanager
def control_lock():
    import msvcrt
    LOGS.mkdir(parents=True, exist_ok=True)
    with (LOGS/'control.lock').open('a+b') as handle:
        # Inspect size, not the locked byte: Windows rejects even a read of a
        # region held by another command before locking() can report contention.
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b'0'); handle.flush()
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RuntimeError('Un démarrage/arrêt DEV est déjà en cours. Attendez sa fin.') from None
        try:
            yield
        finally:
            handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def start(config):
    with control_lock():
        ensure_docker()
        info = container(config)
        if not info['Running']:
            print('Démarrage du conteneur PostgreSQL DEV existant…', flush=True)
            result = run(['docker', 'start', config['container']], timeout=30)
            if result.returncode:
                raise RuntimeError('Échec de docker start ; aucun remplacement du conteneur.')
        deadline = time.monotonic()+90
        while time.monotonic() < deadline:
            info = container(config)
            if info['Running'] and info.get('Health', {}).get('Status') == 'healthy':
                break
            time.sleep(2)
        else:
            raise RuntimeError('PostgreSQL DEV ne devient pas healthy ; aucun lancement applicatif.')
        database(config)
        bundle = published()
        state = processes(); validate_processes(state)
        if state['listeners']:
            result = status(config); display(result)
            if not result['ready']:
                raise RuntimeError('Un runtime DEV existe mais n’est pas prêt. Consultez les journaux ; aucun redémarrage forcé.')
            print('Déjà démarré : aucun processus supplémentaire.')
            return
        if not state['workers']:
            print('Démarrage du runtime HTTPS existant…', flush=True)
            powershell("""
            $ErrorActionPreference='Stop'
            $entry=Start-Process -FilePath $env:IP_DEV_PYTHON -ArgumentList @('-B',$env:IP_DEV_LAUNCHER) -WorkingDirectory $env:IP_DEV_ROOT -RedirectStandardOutput (Join-Path $env:IP_DEV_LOGS 'backend.stdout.log') -RedirectStandardError (Join-Path $env:IP_DEV_LOGS 'backend.stderr.log') -WindowStyle Hidden -PassThru
            ConvertTo-Json -InputObject $entry.Id
            """, capture=False)
        else:
            print('Lanceur déjà présent : attente, sans créer de doublon…', flush=True)
        deadline = time.monotonic()+90
        last_status = None
        while time.monotonic() < deadline:
            state = processes(); validate_processes(state)
            if not state['workers']:
                raise RuntimeError('Le lanceur a quitté. Consultez backend.stderr.log ; pas de migration ou réparation automatique.')
            if state['listeners']:
                last_status = status(config)
                if last_status['ready']:
                    display(last_status)
                    return
            time.sleep(1)
        if last_status:
            display(last_status)
        raise RuntimeError('FastAPI ne devient pas prêt. Consultez les journaux ; aucun autre processus lancé.')


def stop(config, keep_database=False):
    with control_lock():
        state = processes(); validate_processes(state)
        # Check the exact Docker identity before stopping anything.
        available = docker_ready()
        if available:
            container(config)
        if state['workers']:
            expected = ','.join(str(p['ProcessId']) for p in state['workers'])
            powershell("""
            $ErrorActionPreference='Stop'
            foreach($processNumber in @("""+expected+""")) {
                $entry=Get-CimInstance Win32_Process -Filter "ProcessId=$processNumber"
                if ($entry) {
                    if (-not $entry.CommandLine.Replace('\\','/').ToLowerInvariant().Contains($env:IP_DEV_LAUNCHER.Replace('\\','/').ToLowerInvariant())) { throw 'Processus différent ; arrêt refusé' }
                    Stop-Process -Id $processNumber -ErrorAction Stop
                }
            }
            ConvertTo-Json -InputObject $true
            """)
        deadline = time.monotonic()+10
        while processes()['workers'] and time.monotonic() < deadline:
            time.sleep(.5)
        remaining = processes()
        if remaining['workers'] or remaining['listeners']:
            raise RuntimeError('Le runtime reste présent ; PostgreSQL conservé, aucun arrêt global.')
        print('FastAPI DEV arrêté (ou déjà arrêté).')
        if keep_database:
            print('PostgreSQL conservé en fonctionnement (-KeepDatabase).')
        elif available:
            info = container(config)
            if info['Running']:
                result = run(['docker', 'stop', '--time', '30', config['container']], timeout=45)
                if result.returncode:
                    raise RuntimeError('Arrêt PostgreSQL non confirmé.')
            if container(config)['Running']:
                raise RuntimeError('Le conteneur PostgreSQL reste démarré.')
            print('Conteneur PostgreSQL DEV arrêté ; volume et données conservés.')
        else:
            print('Docker indisponible : état du conteneur non vérifiable, aucune commande Docker exécutée.')
        print('Docker Desktop et les autres services ne sont pas arrêtés.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('start', 'stop', 'status'))
    parser.add_argument('--keep-database', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    config = configuration()
    if args.action == 'status':
        state = status(config)
        print(json.dumps(state, ensure_ascii=True)) if args.json else display(state)
        return 0 if state['ready'] else 1
    if args.json or args.keep_database and args.action != 'stop':
        parser.error('Options réservées à status/stop respectivement.')
    start(config) if args.action == 'start' else stop(config, args.keep_database)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print('DEV : '+str(error), file=sys.stderr)
        sys.exit(2)
