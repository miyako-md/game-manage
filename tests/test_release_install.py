"""Installing an uploaded package: the updater's transaction without its download and build."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tarfile
from types import SimpleNamespace

import pytest

from game_assistant import system_update_worker as worker
from game_assistant.system_update_protocol import lock, read_json, write_json_atomic
from tests.test_system_update_worker import FakePlatform, git, installation  # noqa: F401 (fixture)

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('install_release', ROOT / 'scripts/cloud/install_release.py')
release = importlib.util.module_from_spec(spec); spec.loader.exec_module(release)


class PackageRunner:
    """Real Git on local files. Any other network or build command is a failure of the design."""
    def __init__(self):
        self.calls = []
        self.last_failure = None
        self.real = worker.Runner()

    def __call__(self, argv, **kwargs):
        argv = [str(x) for x in argv]
        self.calls.append(argv)
        if argv[0] == 'git':
            assert not any('github.com' in part for part in argv if 'remote' not in argv)
            return self.real(argv, **kwargs)
        if argv[:2] == ['uv', 'sync']:
            (Path(kwargs['cwd']) / '.venv/Scripts').mkdir(parents=True)
            (Path(kwargs['cwd']) / '.venv/Scripts/python.exe').write_text('fake environment')
        else:
            assert argv[0].endswith('python.exe'), argv
        return SimpleNamespace(returncode=0, stdout='')


def site(path, commit, extra=()):
    with tarfile.open(path, 'w:gz') as output:
        for name, text in {'index.html': '<html data-service-mode="cloud"></html>', 'assets/a.js': 'a',
                           'build-info.json': json.dumps({'schema': 1, 'commit': commit})}.items():
            info = tarfile.TarInfo(name); info.size = len(text)
            output.addfile(info, io.BytesIO(text.encode()))
        for info in extra:
            output.addfile(info, io.BytesIO(b'x' * info.size))


def write_package(folder, remote, commit, *, built=None, branch='main', extra=()):
    folder.mkdir()
    subprocess.run(['git', '-C', str(remote), 'bundle', 'create', str(folder / 'release.bundle'), 'refs/heads/main'], check=True, capture_output=True)
    site(folder / 'frontend.tar.gz', built or commit, extra)
    files = {name: worker.digest(folder / name) for name in ('release.bundle', 'frontend.tar.gz')}
    write_json_atomic(folder / 'manifest.json', {'schema': 1, 'source': worker.SOURCE, 'branch': branch, 'commit': commit, 'files': files})
    return folder


@pytest.fixture
def prepared(installation, tmp_path):
    f = installation
    f.package = write_package(tmp_path / 'package', f.remote, f.target)
    f.services = []

    def systemctl(*command):
        f.services.append(command[0])
        return 0

    def run(package=None):
        f.runner = PackageRunner(); f.platform.run = f.runner
        f.updater = release.packaged_updater(worker)(f.worker.config, package or f.package, f.platform, f.runner)
        return release.install(worker, f.updater, systemctl)
    f.install = run
    return f


def refused(f, code, package=None):
    with pytest.raises((worker.UpdateError, worker.ProtocolError), match=code):
        f.install(package)
    assert 'stop' not in f.platform.events and 'stop' not in f.services
    assert (f.root / 'data/database.txt').read_text() == 'original-data'


def test_the_uploaded_commit_and_site_go_live_without_downloading_or_building(prepared):
    f = prepared
    assert f.install() == {'phase': 'completed', 'error': None, 'commit': f.target, 'previous': f.old}
    live = f.worker.config.releases / f.target
    assert (live / 'source.txt').read_text() == 'new' and (live / 'frontend/dist/assets/a.js').read_text() == 'a'
    assert read_json(f.root / 'data/runtime/active-release.json')['commit'] == f.target
    assert not any(part.startswith('npm') or 'build_frontend' in part for argv in f.runner.calls for part in argv)
    assert read_json(f.state / 'status.json')['fetch_source'] == 'package'
    assert f.services == ['is-active', 'stop', 'start']
    assert (f.worker.private / ('backup-' + f.updater.job_id) / '0/database.txt').read_text() == 'original-data'


def test_an_unhealthy_release_is_rolled_back_with_its_data(prepared):
    f = prepared; f.platform.fail_new_health = True
    result = f.install()
    assert (result['phase'], result['error']) == ('rolled_back', 'new_release_health_failed')
    assert (f.root / 'data/database.txt').read_text() == 'original-data'
    assert not (f.root / 'data/runtime/active-release.json').exists()
    assert f.services[-1] == 'start'


def test_a_failed_preparation_leaves_the_site_running_and_can_be_repeated(prepared):
    f = prepared
    original, PackageRunner.__call__ = PackageRunner.__call__, lambda self, argv, **kwargs: (_ for _ in ()).throw(worker.UpdateError('command_failed')) if str(argv[0]) == 'uv' else original(self, argv, **kwargs)
    try:
        result = f.install()
    finally:
        PackageRunner.__call__ = original
    assert (result['phase'], result['error']) == ('failed', 'command_failed')
    assert 'stop' not in f.platform.events and f.services == ['is-active', 'stop', 'start']
    assert f.install()['phase'] == 'completed'


def test_a_changed_package_is_refused_before_anything_stops(prepared):
    f = prepared
    (f.package / 'frontend.tar.gz').write_bytes(b'changed')
    refused(f, 'release_package_modified')


def test_site_and_source_must_be_the_same_commit(prepared, tmp_path):
    refused(prepared, 'frontend_commit_mismatch', write_package(tmp_path / 'other', prepared.remote, prepared.target, built='f' * 40))


def test_the_bundle_must_hold_exactly_the_announced_commit(prepared, tmp_path):
    refused(prepared, 'update_bundle_commit_mismatch', write_package(tmp_path / 'other', prepared.remote, prepared.old))


def test_another_branch_or_an_unrelated_history_is_refused(prepared, tmp_path):
    f = prepared
    refused(f, 'updater_source_policy_mismatch', write_package(tmp_path / 'branch', f.remote, f.target, branch='codex/cloud-qq-public'))
    git(f.remote, 'checkout', '--orphan', 'rewritten'); git(f.remote, 'commit', '-m', 'unrelated'); git(f.remote, 'branch', '-M', 'main')
    refused(f, 'current_not_ancestor', write_package(tmp_path / 'history', f.remote, git(f.remote, 'rev-parse', 'HEAD')))


def test_the_live_commit_is_not_installed_again(prepared):
    f = prepared; f.install(); f.platform.events.clear(); f.services.clear()
    with pytest.raises(worker.UpdateError, match='already_current'):
        f.install()
    assert not f.services and 'stop' not in f.platform.events


def link(name, kind=tarfile.SYMTYPE):
    info = tarfile.TarInfo(name); info.type, info.linkname = kind, '/etc/passwd'
    return info


def plain(name):
    info = tarfile.TarInfo(name); info.size = 1
    return info


@pytest.mark.parametrize('member', [link('assets/link.js'), link('assets/hard.js', tarfile.LNKTYPE), plain('../outside.js'), plain('/etc/outside.js'),
                                    plain('assets/../../outside.js'), plain('C:/outside.js'), plain('assets\\outside.js'), plain('index.html')])
def test_links_escapes_and_duplicates_in_the_site_are_refused(prepared, tmp_path, member):
    f = prepared
    refused(f, 'unsafe_site_archive', write_package(tmp_path / 'other', f.remote, f.target, extra=[member]))
    assert not list(tmp_path.rglob('outside.js'))


@pytest.mark.parametrize('phase,code', [('preparing', 'update_in_progress'), ('recovery_required', 'operator_recovery_required')])
def test_a_running_or_unresolved_job_is_never_interrupted(prepared, phase, code):
    f = prepared
    write_json_atomic(f.worker.journal_path, {'schema': 1, 'job_id': '2' * 32, 'target_sha': f.target, 'previous_sha': f.old, 'phase': phase, 'updated_at': 1})
    refused(f, code)
    assert read_json(f.worker.journal_path)['phase'] == phase


def test_a_waiting_web_request_and_a_busy_queue_are_refused(prepared):
    f = prepared
    write_json_atomic(f.state / 'request.json', f.request)
    refused(f, 'update_already_requested')
    (f.state / 'request.json').unlink()
    with lock(f.state / 'queue.lock'):
        refused(f, 'update_lock_busy')


def test_an_updater_that_was_not_running_stays_stopped(prepared):
    f = prepared
    updater = release.packaged_updater(worker)(f.worker.config, f.package, f.platform, PackageRunner())
    calls = []
    assert release.install(worker, updater, lambda *command: calls.append(command[0]) or 3)['phase'] == 'completed'
    assert calls == ['is-active']


def test_checking_changes_nothing(prepared):
    f = prepared
    before = {path: path.stat().st_mtime_ns for path in f.root.rglob('*') if '.git' not in path.parts}
    updater = release.packaged_updater(worker)(f.worker.config, f.package, f.platform, PackageRunner())
    assert updater.check()['target'] == f.target
    after = {path: path.stat().st_mtime_ns for path in f.root.rglob('*') if '.git' not in path.parts}
    assert {k: v for k, v in after.items() if k != f.worker.private} == {k: v for k, v in before.items() if k != f.worker.private}
