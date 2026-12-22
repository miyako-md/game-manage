"""Packaging on the operator's computer. Nothing here connects to a server or GitHub."""
import json
from pathlib import Path
import subprocess
import tarfile

import pytest

from game_assistant.system_update_worker import digest
from scripts.cloud import publish_release as publish

BRANCH = publish.BRANCH


def git(root, *args):
    return subprocess.run(['git', '-C', str(root), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', *args],
                          check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repository(tmp_path):
    origin, work = tmp_path / 'origin.git', tmp_path / 'work'
    subprocess.run(['git', 'init', '--quiet', '--bare', str(origin)], check=True)
    subprocess.run(['git', 'init', '--quiet', '-b', BRANCH, str(work)], check=True)
    for path in publish.SERVER_FILES.values():
        (work / path).parent.mkdir(parents=True, exist_ok=True)
        (work / path).write_bytes(b'# committed\n')
    git(work, 'add', '.'); git(work, 'commit', '-m', 'release')
    git(work, 'remote', 'add', 'origin', str(origin)); git(work, 'push', '--quiet', 'origin', BRANCH)
    return work


def fake_site(source, commit, mode='cloud'):
    dist = source / 'frontend/dist'; dist.mkdir(parents=True)
    (dist / 'index.html').write_text('site')
    (dist / 'build-info.json').write_text(json.dumps({'commit': commit, 'mode': mode}))


def test_only_the_published_head_with_a_green_ci_run_can_be_packaged(repository):
    head = git(repository, 'rev-parse', 'HEAD')
    asked = []
    assert publish.published_commit(repository, ci=lambda commit: asked.append(commit) or True) == head == asked[0]
    with pytest.raises(publish.PublishError, match='没有通过 CI'):
        publish.published_commit(repository, ci=lambda commit: False)
    (repository / 'local.txt').write_text('not pushed'); git(repository, 'add', '.'); git(repository, 'commit', '-m', 'local only')
    assert publish.published_commit(repository, ci=lambda commit: True) == head
    with pytest.raises(publish.PublishError, match='没有分支'):
        publish.published_commit(repository, branch='missing', ci=lambda commit: True)


def test_the_package_holds_the_commit_and_nothing_from_the_working_tree(repository, tmp_path):
    commit = git(repository, 'rev-parse', 'HEAD')
    git(repository, 'branch', 'private-experiment'); git(repository, 'tag', 'private-tag')
    (repository / 'config.toml').write_text('secret'); (repository / publish.SERVER_FILES['entry.py']).write_text('edited locally')
    package = publish.build_package(commit, tmp_path / 'out', repository, build=fake_site)
    assert {path.name for path in package.iterdir()} == {'manifest.json', 'release.bundle', 'frontend.tar.gz', *publish.SERVER_FILES}
    assert (package / 'entry.py').read_bytes() == b'# committed\n'
    manifest = json.loads((package / 'manifest.json').read_text())
    assert (manifest['commit'], manifest['branch']) == (commit, BRANCH)
    assert manifest['files'] == {name: digest(package / name) for name in ('release.bundle', 'frontend.tar.gz')}
    heads = subprocess.run(['git', 'bundle', 'list-heads', str(package / 'release.bundle')], check=True, capture_output=True, text=True).stdout
    assert heads.split() == [commit, 'refs/heads/' + BRANCH]
    with tarfile.open(package / 'frontend.tar.gz') as site:
        assert sorted(site.getnames()) == ['build-info.json', 'index.html']
    assert [path.name for path in (tmp_path / 'out').iterdir()] == [commit]


def test_a_finished_package_is_reused_and_a_wrong_site_is_never_kept(repository, tmp_path):
    commit = git(repository, 'rev-parse', 'HEAD')
    with pytest.raises(publish.PublishError, match='不一致'):
        publish.build_package(commit, tmp_path / 'out', repository, build=lambda source, _: fake_site(source, 'f' * 40))
    with pytest.raises(publish.PublishError, match='不一致'):
        publish.build_package(commit, tmp_path / 'out', repository, build=lambda source, sha: fake_site(source, sha, 'local'))
    assert not list((tmp_path / 'out').iterdir())
    package = publish.build_package(commit, tmp_path / 'out', repository, build=fake_site)
    assert publish.build_package(commit, tmp_path / 'out', repository, build=None) == package


class Answer(publish.Server):
    def __init__(self, text): self.text = text
    def read(self, script, data=b''): return self.text


def test_paths_come_from_the_installed_updater_and_are_checked():
    exec_start = 'ExecStart={ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 -I -S /opt/gm/.updater/helper/entry.py --config /etc/gm/updater.json ; ignore_errors=no }'
    assert Answer(f'WorkingDirectory=/opt/gm\n{exec_start}\nEnvironment=A=1 PATH=/opt/gm/toolchain/bin:/usr/bin').installation() == {
        'root': '/opt/gm', 'config': '/etc/gm/updater.json', 'path': '/opt/gm/toolchain/bin:/usr/bin'}
    assert Answer(f'WorkingDirectory=/opt/gm\n{exec_start}\nEnvironment=').installation()['path'] == '/usr/local/bin:/usr/bin:/bin'
    for text in ('', f'WorkingDirectory=\n{exec_start}', f'WorkingDirectory=/opt/gm;reboot\n{exec_start}'):
        with pytest.raises(publish.PublishError, match='更新助手'):
            Answer(text).installation()


@pytest.mark.parametrize('result,code,text', [
    ({'phase': 'completed'}, 0, '已完成'), ({'phase': 'checked'}, 0, '没有改动'),
    ({'phase': 'rolled_back', 'error': 'new_release_health_failed'}, 1, '已退回'), ({'phase': 'refused', 'error': 'already_current'}, 1, 'already_current'),
    ({'phase': 'recovery_required'}, 1, '人工恢复'), (None, 1, '没有得到结果')])
def test_only_success_ends_with_zero_and_every_end_is_explained(capsys, result, code, text):
    assert publish.report(result) == code
    assert text in capsys.readouterr().out


def test_following_an_installation_does_not_repeat_the_result_of_the_previous_one(capsys):
    class Lines:
        def lines(self, script):
            return iter(['phase completed', 'phase preparing', 'phase preparing', 'phase completed', 'result {"run": "r1", "phase": "completed"}'])
    assert publish.follow(Lines(), {'root': '/srv/app'}, 'r1') == {'run': 'r1', 'phase': 'completed'}
    assert [line.split(' ', 1)[1] for line in capsys.readouterr().out.splitlines()] == [publish.PHASES['preparing'], publish.PHASES['completed']]
