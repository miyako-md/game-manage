"""Cloud frontend build wrapper; npm itself is replaced."""
from types import SimpleNamespace

import pytest

from scripts.cloud import build_frontend as build


@pytest.mark.parametrize('existing,expected', [(None, build.NODE_HEAP), ('--trace-warnings', '--trace-warnings ' + build.NODE_HEAP)])
def test_build_limits_the_node_heap_and_marks_the_index(tmp_path, monkeypatch, existing, expected):
    monkeypatch.delenv('NODE_OPTIONS', raising=False)
    if existing:
        monkeypatch.setenv('NODE_OPTIONS', existing)
    calls = []

    def run(command, *, cwd, env, check):
        calls.append((command[1:], cwd, env['VITE_SERVICE_MODE'], env['NODE_OPTIONS']))
        (cwd / 'dist').mkdir()
        (cwd / 'dist/index.html').write_text('<html lang="zh-CN">', encoding='utf-8')
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(build.subprocess, 'run', run)
    assert build.main(['--frontend', str(tmp_path)]) == 0
    assert calls == [(['run', 'build'], tmp_path.resolve(), 'cloud', expected)]
    assert (tmp_path / 'dist/index.html').read_text(encoding='utf-8') == '<html data-service-mode="cloud" lang="zh-CN">'


def test_a_failed_build_keeps_its_exit_code(tmp_path, monkeypatch):
    monkeypatch.setattr(build.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(returncode=134))
    assert build.main(['--frontend', str(tmp_path)]) == 134
