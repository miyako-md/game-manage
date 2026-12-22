"""A full installation on a disposable Linux machine: real systemd, API, updater and package.

Run only on a CI host with GA_RUN_RELEASE_REHEARSAL=1, as root. It creates users, services and the
same folders as a real server and refuses to start where any of them exists.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request

import pytest

from game_assistant.system_update_worker import digest
from scripts.cloud import publish_release as publish

pytestmark = pytest.mark.skipif(
    sys.platform != 'linux' or getattr(os, 'geteuid', lambda: -1)() != 0 or os.environ.get('GA_RUN_RELEASE_REHEARSAL') != '1',
    reason='explicit rehearsal on a disposable Linux root host only')

SOURCE = Path(__file__).resolve().parents[1]
ROOT, ETC, DATA, STATE, QQ = map(Path, ('/opt/game-manage-cloud', '/etc/game-manage-cloud', '/var/lib/game-manage-cloud',
                                        '/var/lib/game-manage-updater', '/var/lib/game-manage-qq'))
API, HELPER, BRANCH = 'game-manage.service', publish.HELPER_UNIT, publish.BRANCH
EXTRAS = ['--extra', 'qq', '--extra', 'qq-render']


def sh(*args, **kwargs):
    result = subprocess.run([str(x) for x in args], capture_output=True, text=True, **kwargs)
    assert result.returncode == 0, f'{args}\n{result.stdout[-1500:]}\n{result.stderr[-3000:]}'
    return result.stdout.strip()


def git(root, *args):
    return sh('git', '-C', root, '-c', 'user.name=Rehearsal', '-c', 'user.email=rehearsal@example.invalid', '-c', 'safe.directory=*', *args)


def active(unit):
    return subprocess.run(['systemctl', 'is-active', '--quiet', unit]).returncode == 0


def health(timeout=60):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        try:
            request = urllib.request.Request('http://127.0.0.1:8020/api/health', headers={'Host': 'game.example'})
            with urllib.request.urlopen(request, timeout=2) as response:
                body = json.load(response)
            if body.get('ready'): return body['version']
        except (OSError, ValueError):
            time.sleep(.5)
    pytest.fail('API did not become ready:\n' + sh('journalctl', '--namespace=*', '-n', '40', '--no-pager', '-u', API))


def site(source, commit):
    """The real cloud site built earlier in this CI job, stamped with this commit."""
    dist = source / 'frontend/dist'
    shutil.copytree(SOURCE / 'frontend/dist', dist)
    (dist / 'build-info.json').write_text(json.dumps({'schema': 1, 'source': publish.SOURCE, 'commit': commit, 'mode': 'cloud'}))


def commit_change(origin, message, path, text):
    (origin / path).write_text(text, encoding='utf-8')
    git(origin, 'add', '-A'); git(origin, 'commit', '-q', '-m', message)
    return git(origin, 'rev-parse', 'HEAD')


@pytest.fixture(scope='module')
def machine(tmp_path_factory):
    import pwd
    for path in (ROOT, ETC, DATA, STATE, QQ, Path('/etc/game-manage-qq'), Path('/etc/systemd/system') / API):
        assert not path.exists(), f'{path} exists: this is not a disposable machine'
    # Hosted CI images give /opt a default ACL that makes everything created there writable for
    # everyone, whatever the umask. The updater rightly refuses to live in such a folder.
    sh('setfacl', '-b', '-k', '/opt'); os.chmod('/opt', 0o755)
    os.umask(0o022)
    for user in ('game-manage-cloud', 'game-manage-qq', 'game-manage-build'):
        sh('useradd', '--system', '--user-group', '--no-create-home', '--shell', '/usr/sbin/nologin', user)
    api = pwd.getpwnam('game-manage-cloud')
    assert shutil.which('uv', path='/usr/local/bin'), 'the CI step installs uv there'

    origin = tmp_path_factory.mktemp('origin')
    archive = subprocess.run(['git', '-C', str(SOURCE), '-c', 'safe.directory=*', 'archive', 'HEAD'], check=True, capture_output=True).stdout
    subprocess.run(['tar', '-xf', '-', '-C', str(origin)], input=archive, check=True)
    git(origin, 'init', '-q', '-b', BRANCH); git(origin, 'add', '-A'); git(origin, 'commit', '-q', '-m', 'live')
    live = git(origin, 'rev-parse', 'HEAD')

    release = ROOT / 'releases' / live
    release.parent.mkdir(parents=True)
    assert not release.parent.stat().st_mode & 0o022, sh('getfacl', '/opt', release.parent)
    sh('git', 'clone', '-q', origin, release)
    cache = ROOT / 'releases/.build-cache' / ('uv-' + digest(release / 'uv.lock')[:16])
    cache.mkdir(parents=True)
    sh('uv', 'sync', '--locked', '--no-dev', *EXTRAS, cwd=release, env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': str(tmp_path_factory.mktemp('home')),
       'UV_CACHE_DIR': str(cache), 'UV_LINK_MODE': 'copy', 'UV_NO_MANAGED_PYTHON': '1'})
    sh('chown', '-R', 'game-manage-build:game-manage-build', cache); cache.chmod(0o700)
    site(release, live)
    (release / 'release.json').write_text(json.dumps({'schema': 1, 'commit': live, 'frontend_commit': live, 'source': publish.SOURCE, 'branch': BRANCH}))
    (ROOT / 'current').symlink_to(release, target_is_directory=True)

    for path, owner in ((DATA, 'game-manage-cloud'), (DATA / 'data', 'game-manage-cloud'), (QQ, 'game-manage-qq')):
        sh('install', '-d', '-m', '0700', '-o', owner, '-g', owner, path)
    ETC.mkdir(mode=0o755); Path('/etc/game-manage-qq').mkdir()
    (ETC / 'service.env').write_text(''); Path('/etc/game-manage-qq/service.env').write_text('')
    (ETC / 'grants.key').write_bytes(os.urandom(32)); os.chown(ETC / 'grants.key', api.pw_uid, api.pw_gid); (ETC / 'grants.key').chmod(0o600)
    (ETC / 'cloud.toml').write_text(f'''cloud_accounts_enabled = true
cloud_db_path = "{DATA}/identity.db"
cloud_data_root = "{DATA}/data"
cloud_credentials_key_path = "{ETC}/grants.key"
cloud_allowed_origins = ["https://game.example"]
wuwa_enabled = false
nte_enabled = false
endfield_enabled = false
bilibili_sources = {{}}
qq_images_enabled = false
qq_browser_render_enabled = false
system_update_enabled = true
system_update_branch = "{BRANCH}"
system_update_install_root = "{ROOT}"
system_update_state_dir = "{STATE}"
[runtime]
host = "127.0.0.1"
port = 8020
frontend_dist = "{release}/frontend/dist"
''')
    example = json.loads((SOURCE / 'deploy/cloud/updater.example.json').read_text())
    (ETC / 'updater.json').write_text(json.dumps({**example, 'branch': BRANCH}))
    for name in ('game-manage.service', 'game-manage-qq.service'):
        shutil.copyfile(SOURCE / 'deploy/cloud' / name, Path('/etc/systemd/system') / name)
    installer = release / 'scripts/system-update-install-linux.py'
    sh('/usr/bin/python3', '-I', '-S', installer, '--config', ETC / 'updater.json', '--install')
    sh('systemctl', 'daemon-reload'); sh('systemctl', 'start', API)
    assert health() == {'commit': live, 'frontend_commit': live}
    assert active(HELPER)
    # Something only the live data has: it must survive every installation and rollback.
    with sqlite3.connect(DATA / 'identity.db') as db:
        db.execute("INSERT INTO users(user_id,username,password_hash,is_admin) VALUES('rehearsal','rehearsal','x',0)")
    server = publish.Server(None, shell=['bash', '-c'])
    return {'origin': origin, 'server': server, 'installed': server.installation(), 'packages': tmp_path_factory.mktemp('packages'), 'live': live}


def users():
    with sqlite3.connect(f'file:{DATA}/identity.db?mode=ro', uri=True) as db:
        return [row[0] for row in db.execute('SELECT user_id FROM users')]


def upload(machine, commit):
    package = publish.build_package(commit, machine['packages'], machine['origin'], build=site)
    return publish.upload(machine['server'], machine['installed'], package)


def install(machine, folder):
    run = publish.start(machine['server'], machine['installed'], folder)
    result = publish.follow(machine['server'], machine['installed'], run)
    assert result is None or result.pop('run') == run
    return result


def test_1_checking_an_uploaded_package_changes_nothing(machine):
    machine['next'] = commit_change(machine['origin'], 'next', 'CHANGELOG.md', 'rehearsal\n')
    machine['folder'] = upload(machine, machine['next'])
    before = sorted(path.name for path in (ROOT / 'releases').iterdir())
    result = publish.start(machine['server'], machine['installed'], machine['folder'], check=True)
    assert (result['phase'], result['current'], result['target']) == ('checked', machine['live'], machine['next'])
    assert result['services'] == {'api_active': True, 'qq_active': False}
    assert sorted(path.name for path in (ROOT / 'releases').iterdir()) == before
    assert health()['commit'] == machine['live'] and active(HELPER)


def test_2_a_release_goes_live_without_node_or_github(machine):
    result = install(machine, machine['folder'])
    assert result == {'phase': 'completed', 'error': None, 'commit': machine['next'], 'previous': machine['live']}, sh('journalctl', '-u', publish.INSTALL_UNIT, '--no-pager', '-n', '40')
    assert health() == {'commit': machine['next'], 'frontend_commit': machine['next']}
    assert (ROOT / 'current').resolve().name == machine['next']
    assert users() == ['rehearsal'] and active(HELPER)
    assert not (ROOT / 'current/frontend/node_modules').exists()
    owners = {(path.lstat().st_uid, path.lstat().st_gid) for path in (ROOT / 'releases' / machine['next']).rglob('*')}
    assert owners == {(0, 0)}


def test_3_a_release_that_does_not_start_is_rolled_back_with_its_data(machine):
    path = 'src/game_assistant/cloud_app.py'
    good = (machine['origin'] / path).read_text(encoding='utf-8')
    broken = commit_change(machine['origin'], 'broken', path, good.replace('def create_cloud_app(', 'def create_cloud_app(*_, **__):\n    raise OSError("rehearsal")\n\n\ndef _unused(', 1))
    result = install(machine, upload(machine, broken))
    assert (result['phase'], result['error']) == ('rolled_back', 'new_release_health_failed')
    assert health() == {'commit': machine['next'], 'frontend_commit': machine['next']}
    assert users() == ['rehearsal'] and active(HELPER)
    machine['fixed'] = commit_change(machine['origin'], 'fixed', path, good)


def test_4_a_killed_installation_leaves_the_site_alone_and_can_be_repeated(machine):
    folder = upload(machine, machine['fixed'])
    with ThreadPoolExecutor() as pool:
        running = pool.submit(install, machine, folder)
        journal = ROOT / '.updater/journal.json'
        until = time.monotonic() + 60
        while json.loads(journal.read_text()).get('target_sha') != machine['fixed']:
            assert time.monotonic() < until
            time.sleep(.1)
        time.sleep(1)
        assert json.loads(journal.read_text())['phase'] == 'preparing'
        sh('systemctl', 'kill', '--signal=KILL', publish.INSTALL_UNIT)
        assert running.result(timeout=60) is None, 'a killed run must not report the previous result'
    until = time.monotonic() + 30
    while not (active(HELPER) and json.loads(journal.read_text())['phase'] == 'failed'):
        assert time.monotonic() < until, 'the web updater did not come back and settle the interrupted job'
        time.sleep(.5)
    assert health()['commit'] == machine['next']
    assert install(machine, folder)['phase'] == 'completed'
    assert health() == {'commit': machine['fixed'], 'frontend_commit': machine['fixed']}
    assert users() == ['rehearsal'] and active(HELPER)
