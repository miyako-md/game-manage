"""Install one uploaded release on the server; the server neither downloads nor builds it.

publish_release.py uploads the package and starts this file as root, in a transient systemd unit:
  /usr/bin/python3 -I -S install_release.py --config <operator config> --unit <that unit>

It runs the installed updater's own transaction (backup, switch, health check, rollback, recovery
journal) with two steps replaced: the commit comes from the uploaded Git bundle instead of github.com,
and the site was built elsewhere. The updater service is stopped meanwhile, so the two never overlap.
"""
import argparse
import importlib.util
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid

HELPER_UNIT = 'game-manage-updater.service'
BUNDLE, SITE = 'release.bundle', 'frontend.tar.gz'
SITE_FILES_LIMIT, SITE_BYTES_LIMIT = 2000, 256 * 1024**2


def read_package(worker, directory):
    """The checked manifest of an uploaded package."""
    manifest = worker.read_json(directory / 'manifest.json')
    files = manifest.get('files')
    if (set(manifest) != {'schema', 'source', 'branch', 'commit', 'files'} or manifest['schema'] != 1
            or manifest['source'] != worker.SOURCE or manifest['branch'] not in worker.SOURCE_BRANCHES
            or not worker.valid_sha(manifest['commit']) or not isinstance(files, dict) or set(files) != {BUNDLE, SITE}):
        worker.fail('invalid_release_package')
    for name, expected in files.items():
        if worker.digest(worker.safe_path(directory / name)) != expected:
            worker.fail('release_package_modified')
    return manifest


def unpack_site(worker, archive, dist):
    """Plain files below `dist` only: no links, no absolute or parent paths, no duplicates."""
    count = size = 0
    dist.mkdir()
    with tarfile.open(archive, 'r:gz') as incoming:
        for member in incoming:
            path = PurePosixPath(member.name)
            count, size = count + 1, size + member.size
            if (not member.isfile() or path.is_absolute() or '..' in path.parts or str(path) != member.name
                    or '\\' in member.name or ':' in member.name):
                worker.fail('unsafe_site_archive')
            if count > SITE_FILES_LIMIT or size > SITE_BYTES_LIMIT:
                worker.fail('site_archive_too_large')
            target = dist.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                worker.fail('unsafe_site_archive')
            with target.open('xb') as output:
                shutil.copyfileobj(incoming.extractfile(member), output)
            target.chmod(0o644)
    # Readable for the unprivileged check that follows, whatever umask this service runs with.
    for folder in (dist, *(path for path in dist.rglob('*') if path.is_dir())):
        folder.chmod(0o755)


def packaged_updater(worker):
    """The updater class of `worker` (the module loaded for this run) fed from an uploaded package."""
    class PackagedUpdater(worker.Updater):
        def __init__(self, config, package, platform=None, run=None):
            super().__init__(config, platform, run)
            self.package = worker.safe_path(package)
            self.manifest = read_package(worker, self.package)
            if self.manifest['branch'] != config.branch:
                worker.fail('updater_source_policy_mismatch')
            self.job_id = uuid.uuid4().hex
            self.refused = None

        def check(self):
            """Everything that can be verified without changing the installation."""
            target = self.manifest['commit']
            previous, current = self.platform.current()
            state = self.platform.preflight(previous)
            with tempfile.TemporaryDirectory(prefix='.package-check-', dir=self.private) as folder:
                cache = Path(folder) / 'repository.git'
                self.run(['git', 'init', '--bare', cache], timeout=30)
                self.fetch_target(cache, target)
                if current == target:
                    worker.fail('already_current')
                if self.run(['git', '-C', cache, 'merge-base', '--is-ancestor', current, target], check=False, timeout=30).returncode:
                    worker.fail('current_not_ancestor')
                unpack_site(worker, self.package / SITE, Path(folder) / 'dist')
                if worker.read_json(Path(folder) / 'dist/build-info.json').get('commit') != target:
                    worker.fail('frontend_commit_mismatch')
            return {'current': current, 'target': target, 'services': state}

        def refuse_other_jobs(self):
            if (self.config.state_dir / 'request.json').exists():
                worker.fail('update_already_requested')
            try:
                phase = worker.read_json(self.journal_path).get('phase')
            except FileNotFoundError:
                return
            if phase == 'recovery_required' or phase in worker.ACTIVE_PHASES:
                worker.fail('operator_recovery_required' if phase == 'recovery_required' else 'update_in_progress')

        def claim(self):
            """The operator started this job, so there is no web request to read."""
            try:
                with worker.lock(self.config.state_dir / 'queue.lock'):
                    self.refuse_other_jobs()
                    _, current = self.platform.current()
                    self.current_job = {'schema': 1, 'job_id': self.job_id, 'target_sha': self.manifest['commit'],
                                        'previous_sha': current, 'phase': 'queued', 'updated_at': time.time()}
                    self.phase('preparing')
            except (worker.UpdateError, worker.ProtocolError) as error:
                self.refused = str(error)
                return False
            return True

        def fetch_target(self, cache, target):
            ref, bundle = 'refs/heads/' + self.config.branch, self.package / BUNDLE
            if self.run(['git', '-C', cache, 'bundle', 'verify', bundle], check=False, timeout=120).returncode:
                worker.fail('invalid_update_bundle')
            heads = self.run(['git', '-C', cache, 'bundle', 'list-heads', bundle, ref], check=False, timeout=60)
            if heads.returncode or heads.stdout.split() != [target, ref]:
                worker.fail('update_bundle_commit_mismatch')
            self.run(['git', '-C', cache, 'fetch', '--no-tags', '--force', bundle, ref + ':refs/remotes/official/main'], timeout=180)
            return 'package'

        def build_frontend(self, release, python, environment, options, dependency_step):
            unpack_site(worker, self.package / SITE, release / 'frontend/dist')
            # The same check the API makes when it starts, but before anything is stopped.
            self.run([python, '-c', 'from game_assistant.cloud_web_ui import validate_dist; validate_dist("frontend/dist")'],
                     cwd=release, env=environment, **options)

        def result(self):
            job = self.current_job or {}
            if self.refused or job.get('job_id') != self.job_id:
                return {'phase': 'refused', 'error': self.refused or 'operator_recovery_required'}
            return {'phase': job['phase'], 'error': job.get('error_code'), 'commit': job['target_sha'], 'previous': job['previous_sha']}
    return PackagedUpdater


def install(worker, updater, systemctl):
    """One complete job. The web updater is stopped for it and started again whatever happens."""
    updater.check()
    # While this lock is held the web updater cannot pick up a request, so it is stopped between jobs.
    with worker.lock(updater.config.state_dir / 'queue.lock'):
        updater.refuse_other_jobs()
        running = systemctl('is-active', '--quiet', HELPER_UNIT) == 0
        if running and systemctl('stop', HELPER_UNIT):
            worker.fail('updater_did_not_stop')
    try:
        updater.serve(once=True)
    finally:
        if running:
            systemctl('start', HELPER_UNIT)
    return updater.result()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--unit', required=True, help='The transient unit this process runs in')
    parser.add_argument('--run', default='', help='Repeated in the result, to tell runs apart')
    parser.add_argument('--check', action='store_true', help='Verify the package and the installation, change nothing')
    args = parser.parse_args(argv)
    here = Path(__file__).absolute().parent
    spec = importlib.util.spec_from_file_location('_game_manage_bootstrap', here / 'entry.py')
    bootstrap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bootstrap)
    bootstrap.require_isolated_system_python()
    worker = bootstrap.load_bundle(here)
    try:
        updater = packaged_updater(worker)(worker.load_config(args.config), here, run=worker.Runner(args.unit))
        if args.check:
            result = {'phase': 'checked', **updater.check()}
        else:
            result = install(worker, updater, lambda *command: subprocess.run(['systemctl', *command], check=False).returncode)
    except (worker.UpdateError, worker.ProtocolError) as error:
        result = {'phase': 'refused', 'error': str(error)}
    print(json.dumps({'run': args.run, **result}), flush=True)
    return 0 if result['phase'] in ('checked', 'completed') else 1


if __name__ == '__main__':
    raise SystemExit(main())
