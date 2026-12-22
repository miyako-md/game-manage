"""Build the cloud site on this computer and install it on the server over SSH.

  python scripts/cloud/publish_release.py build                      package the published commit
  python scripts/cloud/publish_release.py check   --server gm-admin  upload it and verify, change nothing
  python scripts/cloud/publish_release.py install --server gm-admin  upload it, ask, then switch
  python scripts/cloud/publish_release.py status  --server gm-admin  show or follow the last installation

Only the head of the deployment branch with a successful CI run can be packaged. The server part is
install_release.py. It runs there as a service of its own, so a lost connection does not interrupt it.
"""
import argparse
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import uuid

try:
    from .package_release import PackageError, archive_tree, export_source, sha256
except ImportError:
    from package_release import PackageError, archive_tree, export_source, sha256

REPO = Path(__file__).resolve().parents[2]
BRANCH = 'codex/cloud-qq-public'
SOURCE = 'miyako-md/game-manage'
SITE_URL = 'https://game.rekibot.cloud'
HELPER_UNIT = 'game-manage-updater.service'
INSTALL_UNIT = 'game-manage-release-install.service'
# The server runs these copies from the package, taken from the packaged commit itself.
SERVER_FILES = {'install_release.py': 'scripts/cloud/install_release.py', 'entry.py': 'scripts/system-update-helper.py',
                'system_update_worker.py': 'src/game_assistant/system_update_worker.py',
                'system_update_protocol.py': 'src/game_assistant/system_update_protocol.py'}
PHASES = {'queued': '已开始', 'preparing': '准备新版本（网站照常运行）', 'stopping': '停止服务', 'backing_up': '备份数据', 'activating': '切换版本',
          'restarting': '启动服务', 'verifying': '检查网站', 'completed': '已完成', 'failed': '准备失败，网站没有变化',
          'rolled_back': '新版本检查未通过，已退回原版本和原数据', 'recovery_required': '需要人工恢复，不要重复安装'}
FINISHED = {'completed', 'failed', 'rolled_back', 'recovery_required'}
SERVER_PATH = re.compile(r'/[A-Za-z0-9._/-]+')


class PublishError(RuntimeError):
    pass


def output(args, **kwargs):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace', **kwargs)
    if result.returncode:
        raise PublishError(f"{args[0]} 执行失败：{(result.stderr or result.stdout).strip()[-600:]}")
    return result.stdout.strip()


def git(*args, repo=REPO):
    return output(['git', '-C', str(repo), '-c', 'core.autocrlf=false', *args])


def published_commit(repo=REPO, branch=BRANCH, ci=None):
    """The deployment branch's commit on GitHub, when its CI run succeeded."""
    head = git('ls-remote', 'origin', 'refs/heads/' + branch, repo=repo).split('\t')[0]
    if not re.fullmatch('[0-9a-f]{40}', head):
        raise PublishError(f'GitHub 上没有分支 {branch}')
    git('fetch', '--quiet', 'origin', 'refs/heads/' + branch, repo=repo)
    if not (ci or ci_succeeded)(head):
        raise PublishError(f'提交 {head[:7]} 没有通过 CI，不能发布')
    return head


def ci_succeeded(commit):
    runs = json.loads(output(['gh', 'run', 'list', '--repo', SOURCE, '--workflow', 'ci.yml', '--commit', commit,
                              '--status', 'success', '--limit', '1', '--json', 'headSha']))
    return bool(runs) and runs[0]['headSha'] == commit


def build_site(source, commit):
    npm = shutil.which('npm')
    if not npm:
        raise PublishError('没有找到 npm，请先安装 Node.js 22 或更高版本')
    # No Vite variables and no local settings of this computer reach the build.
    env = {key: value for key, value in os.environ.items() if not key.startswith(('VITE_', 'GA_'))}
    env['GA_BUILD_COMMIT'] = commit
    for label, args in (('安装前端依赖', [npm, 'ci', '--no-audit', '--no-fund', '--registry=https://registry.npmjs.org']),
                        ('构建网页', [sys.executable, str(source / 'scripts/cloud/build_frontend.py'), '--frontend', '.'])):
        print(label, flush=True)
        output(args, cwd=source / 'frontend', env=env)


def build_package(commit, destination, repo=REPO, branch=BRANCH, build=build_site):
    """Everything the server needs for this commit, from Git only, never from the working tree."""
    final = destination / commit
    if (final / 'manifest.json').is_file():
        return final
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.building-', dir=destination, ignore_cleanup_errors=True) as folder:
        work = Path(folder); source, package = work / 'source', work / 'package'
        source.mkdir(); package.mkdir()
        raw = subprocess.run(['git', '-C', str(repo), '-c', 'core.autocrlf=false', 'archive', '--format=tar', commit], check=True, capture_output=True).stdout
        epoch = int(git('show', '-s', '--format=%ct', commit, repo=repo))
        export_source(raw, source, work / 'source.tar.gz', epoch)
        build(source, commit)
        dist = source / 'frontend/dist'
        info = json.loads((dist / 'build-info.json').read_text(encoding='utf-8'))
        if (info.get('commit'), info.get('mode')) != (commit, 'cloud'):
            raise PublishError('构建出的网页与提交不一致')
        archive_tree(dist, package / 'frontend.tar.gz', epoch)
        # A repository holding this branch only, so the bundle carries no other branch or tag.
        mirror = work / 'mirror.git'
        output(['git', 'init', '--quiet', '--bare', str(mirror)])
        git('fetch', '--quiet', '--no-tags', str(repo), f'{commit}:refs/heads/{branch}', repo=mirror)
        git('bundle', 'create', '--quiet', str(package / 'release.bundle'), 'refs/heads/' + branch, repo=mirror)
        for name, path in SERVER_FILES.items():
            shutil.copyfile(source / path, package / name)
        manifest = {'schema': 1, 'source': SOURCE, 'branch': branch, 'commit': commit,
                    'files': {name: sha256(package / name) for name in ('release.bundle', 'frontend.tar.gz')}}
        (package / 'manifest.json').write_text(json.dumps(manifest, indent=1) + '\n', encoding='utf-8', newline='\n')
        os.replace(package, final)
    return final


class Server:
    def __init__(self, host, shell=None):
        # `shell` replaces SSH in the rehearsal on a disposable machine.
        self.shell = shell or ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=15', host]

    def command(self, script):
        return [*self.shell, 'bash -c ' + shlex.quote('set -euo pipefail\n' + script)]

    def read(self, script, data=b''):
        """Run a script to its end and return what it printed."""
        result = subprocess.run(self.command(script), input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode:
            raise PublishError('服务器执行失败：' + result.stderr.decode('utf-8', 'replace').strip()[-600:])
        return result.stdout.decode('utf-8').strip()

    def lines(self, script):
        """Yield what a script prints while it runs."""
        process = subprocess.Popen(self.command(script), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True, encoding='utf-8')
        yield from (line.strip() for line in process.stdout)
        if process.wait():
            raise PublishError('与服务器的连接断开。安装不受影响，用 status 查看进度')

    def installation(self):
        """Paths of the installed updater, as its own service states them."""
        text = self.read(f'systemctl show {HELPER_UNIT} -p WorkingDirectory -p ExecStart -p Environment')
        values = dict(line.split('=', 1) for line in text.splitlines() if '=' in line)
        config = re.search(r'--config (\S+)', values.get('ExecStart', ''))
        path = re.search(r'(?:^|\s)PATH=(\S+)', values.get('Environment', ''))
        root = values.get('WorkingDirectory', '')
        search = path[1] if path else '/usr/local/bin:/usr/bin:/bin'
        if not config or not all(SERVER_PATH.fullmatch(value) for value in (root, config[1], *search.split(':'))):
            raise PublishError('服务器上没有找到更新助手的安装信息')
        return {'root': root, 'config': config[1], 'path': search}


def upload(server, installed, package):
    """Copy the package into a root-only folder and verify it there against this computer's hashes."""
    names = sorted(['manifest.json', 'release.bundle', 'frontend.tar.gz', *SERVER_FILES])
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w') as archive:
        for name in names:
            archive.add(package / name, arcname=name)
    commit = json.loads((package / 'manifest.json').read_text(encoding='utf-8'))['commit']
    inbound = installed['root'] + '/.updater/inbound'
    folder = f'{inbound}/release-{commit}'
    hashes = '\n'.join(f'{sha256(package / name)}  {name}' for name in names)
    server.read(f'''
umask 077
incoming=$(mktemp -d); trap 'rm -rf -- "$incoming"' EXIT
tar -xf - --no-same-owner -C "$incoming"
sudo test -d {inbound} || sudo install -d -o root -g root -m 0700 {inbound}
sudo rm -rf -- {folder}
sudo install -d -o root -g root -m 0700 {folder}
for name in {' '.join(names)}; do sudo install -o root -g root -m 0400 "$incoming/$name" "{folder}/$name"; done
printf '%s\\n' {shlex.quote(hashes)} | sudo sh -c 'cd {folder} && sha256sum -c --quiet --strict -'
''', stream.getvalue())
    return folder


def start(server, installed, folder, check=False):
    """Run install_release.py on the server as a service that outlives this connection.

    A check is waited for and its result returned; an installation returns its run ID for follow().
    """
    run = uuid.uuid4().hex
    python = f"/usr/bin/python3 -I -S {folder}/install_release.py --config {installed['config']} --unit {INSTALL_UNIT} --run {run}{' --check' if check else ''}"
    printed = server.read(f'''
if systemctl is-active --quiet {INSTALL_UNIT}; then echo '已有一次安装正在进行' >&2; exit 1; fi
sudo systemctl reset-failed {INSTALL_UNIT} 2>/dev/null || true
restart=()
if systemctl is-active --quiet {HELPER_UNIT}; then restart=("--property=ExecStopPost=/usr/bin/systemctl start {HELPER_UNIT}"); fi
sudo systemd-run --quiet --unit={INSTALL_UNIT} --service-type=exec {'--wait --pipe' if check else ''} --setenv=PATH={installed['path']} \\
  --property=KillMode=control-group --property=MemoryMax=256M --property=UMask=0077 "${{restart[@]}}" {python} {'|| true' if check else ''}
''')
    if not check:
        return run
    results = [json.loads(line) for line in printed.splitlines() if line.startswith('{')]
    return results[-1] if results else None


def journal(server, installed):
    text = server.read(f"sudo cat {installed['root']}/.updater/journal.json 2>/dev/null || echo '{{}}'")
    return json.loads(text)


def follow(server, installed, run=None):
    """Print each phase until the installation service ends; returns the result of this run, if it gave one."""
    read = 'import json,sys; print(json.load(open(sys.argv[1])).get("phase",""))'
    last = result = None
    for line in server.lines(f'''
while :; do
  state=$(systemctl show {INSTALL_UNIT} -p ActiveState --value)
  echo "phase $(sudo /usr/bin/python3 -I -S -c {shlex.quote(read)} {installed['root']}/.updater/journal.json 2>/dev/null || true)"
  case "$state" in active|activating|deactivating) sleep 2;; *) break;; esac
done
sudo journalctl --sync
echo "result $(sudo journalctl -u {INSTALL_UNIT} -o cat -n 200 --no-pager | grep '^{{"run": "{run or 'none'}"' | tail -1)"
'''):
        kind, _, value = line.partition(' ')
        if kind == 'phase' and value and value != last:
            if run and last is None and value in FINISHED:
                continue  # still the previous installation; this one has not written its first phase
            last = value
            print(f"{time.strftime('%H:%M:%S')} {PHASES.get(value, value)}", flush=True)
        elif kind == 'result' and value:
            result = json.loads(value)
    return result


def live_version(url=SITE_URL):
    with urllib.request.urlopen(url + '/api/health', timeout=20) as response:
        body = json.load(response)
    return body['version'] if body.get('ready') else {}


def report(result):
    phase = (result or {}).get('phase')
    text = {'checked': '检查通过，没有改动服务器', 'refused': '没有开始安装'}.get(phase) or PHASES.get(phase) or '没有得到结果，用 status 查看'
    print(text + (f"（{result['error']}）" if result and result.get('error') else ''))
    return 0 if phase in ('checked', 'completed') else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('build', 'check', 'install', 'status'))
    parser.add_argument('--server', help='SSH host with sudo, e.g. gm-admin')
    parser.add_argument('--output', type=Path, default=REPO / 'dist/cloud-release', help='Where packages are kept')
    args = parser.parse_args(argv)
    if args.action != 'build' and not args.server:
        parser.error('--server is required')
    if args.action == 'status':
        server = Server(args.server); installed = server.installation()
        follow(server, installed); job = journal(server, installed)
        print(f"最近一次更新：{str(job.get('previous_sha'))[:7]} → {str(job.get('target_sha'))[:7]}")
        return report({'phase': job.get('phase'), 'error': job.get('error_code')})
    commit = published_commit()
    package = build_package(commit, args.output)
    print(f'发布包 {commit[:7]}：{package}（{sum(path.stat().st_size for path in package.iterdir()) / 1048576:.1f} MB）')
    if args.action == 'build':
        return 0
    server = Server(args.server); installed = server.installation()
    folder = upload(server, installed, package)
    print('已上传，正在核对')
    checked = start(server, installed, folder, check=True)
    if args.action == 'check' or not checked or checked['phase'] != 'checked':
        return report(checked)
    print(f"将把线上从 {checked['current'][:7]} 更新到 {commit[:7]}。切换时网站和 QQ 查询会短暂中断。")
    if input(f'输入 {commit[:7]} 确认：').strip() != commit[:7]:
        print('已取消，没有改动线上版本')
        return 1
    run = start(server, installed, folder)
    # A run that was killed prints no result; the journal then says where it ended.
    code = report(follow(server, installed, run) or {'phase': journal(server, installed).get('phase')})
    if code == 0:
        server.read(f'sudo rm -rf -- {folder}')
        version = live_version()
        if (version.get('commit'), version.get('frontend_commit')) != (commit, commit):
            print('服务器已完成切换，但从公网看到的版本不一致，请检查')
            return 1
        print(f'{SITE_URL} 已是 {commit[:7]}')
    return code


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (PublishError, PackageError, OSError, subprocess.SubprocessError) as error:
        print(f'发布中止：{error}', file=sys.stderr)
        raise SystemExit(1) from None
