"""Cloud frontend build wrapper; npm itself is replaced."""
from types import SimpleNamespace

import pytest

from game_assistant.cloud_web_ui import validate_dist
from game_assistant.system_update_worker import LinuxPlatform
from scripts.cloud import build_frontend as build


def write_build(dist, tag='A'):
    """What the two npm builds leave behind: each page with a lazily loaded chunk of its own."""
    (dist / 'assets').mkdir(parents=True, exist_ok=True)
    for page, prefix in (('index.html', ''), ('next.html', 'web-')):
        (dist / page).write_text(f'<!doctype html>\n<html lang="zh-CN">\n  <head>\n    <title>{page}</title>\n'
                                 f'    <script type="module" crossorigin src="/assets/{prefix}main-{tag}.js"></script>\n'
                                 f'    <link rel="stylesheet" crossorigin href="/assets/{prefix}main-{tag}.css">\n  </head></html>\n', encoding='utf-8')
        (dist / f'assets/{prefix}main-{tag}.js').write_text(f'import("./{prefix}Page-{tag}.js")', encoding='utf-8')
        (dist / f'assets/{prefix}main-{tag}.css').write_text(f'@font-face{{src:url(/assets/{prefix}font-{tag}.woff2)}}', encoding='utf-8')
        (dist / f'assets/{prefix}Page-{tag}.js').write_text('', encoding='utf-8')
        (dist / f'assets/{prefix}font-{tag}.woff2').write_text('', encoding='utf-8')
    return dist


def title(dist, page):
    return (dist / page).read_text(encoding='utf-8').split('<title>')[1].split('</title>')[0]


@pytest.mark.parametrize('existing,expected', [(None, build.NODE_HEAP), ('--trace-warnings', '--trace-warnings ' + build.NODE_HEAP)])
def test_both_builds_run_in_order_with_a_limited_node_heap(tmp_path, monkeypatch, existing, expected):
    monkeypatch.delenv('NODE_OPTIONS', raising=False)
    if existing:
        monkeypatch.setenv('NODE_OPTIONS', existing)
    calls = []

    def run(command, *, cwd, env, check):
        calls.append((command[1:], cwd, env['VITE_SERVICE_MODE'], env['NODE_OPTIONS']))
        write_build(cwd / 'dist')
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(build.subprocess, 'run', run)
    assert build.main(['--frontend', str(tmp_path)]) == 0
    assert calls == [(['run', script], tmp_path.resolve(), 'cloud', expected) for script in ('build', 'build:web')]
    validate_dist(tmp_path / 'dist')


@pytest.mark.parametrize('failing', ['build', 'build:web'])
def test_a_failed_build_keeps_its_exit_code_and_marks_nothing(tmp_path, monkeypatch, failing):
    calls = []

    def run(command, *, cwd, **_):
        calls.append(command[-1])
        if command[-1] == 'build': write_build(cwd / 'dist')
        return SimpleNamespace(returncode=134 if command[-1] == failing else 0)

    monkeypatch.setattr(build.subprocess, 'run', run)
    assert build.main(['--frontend', str(tmp_path)]) == 134
    assert calls[-1] == failing
    assert build.CLOUD_MARK not in (tmp_path / 'dist/index.html').read_text(encoding='utf-8')


@pytest.mark.parametrize('stage,pages', [
    ('trial', {'index.html': 'index.html', 'next.html': 'next.html'}),
    ('switched', {'index.html': 'next.html', 'next.html': 'next.html', 'classic.html': 'index.html'}),
])
def test_each_stage_answers_its_addresses_with_marked_pages(tmp_path, stage, pages):
    dist = write_build(tmp_path / 'dist')
    assert build.finish_pages(dist, stage) == sorted(pages)
    assert {path.name: title(dist, path.name) for path in dist.glob('*.html')} == pages
    for page in pages:
        text = (dist / page).read_text(encoding='utf-8')
        assert text.count(build.CLOUD_MARK) == 1
        assert b'\r' not in (dist / page).read_bytes()
        assert ('companion-assets' in text) == (page == 'index.html')
        assert ('data-former-page="/classic.html"' in text) == (stage == 'switched' and page != 'classic.html')
    validate_dist(dist)


@pytest.mark.parametrize('before,after', [('trial', 'trial'), ('trial', 'switched'), ('switched', 'switched'), ('switched', 'trial')])
def test_an_update_keeps_every_file_open_tabs_of_both_interfaces_can_still_request(tmp_path, before, after):
    previous, release = tmp_path / 'previous', tmp_path / 'release'
    build.finish_pages(write_build(previous / 'frontend/dist', 'OLD'), before)
    build.finish_pages(write_build(release / 'frontend/dist', 'NEW'), after)
    LinuxPlatform.retain_render_assets(SimpleNamespace(previous=previous, runtime_data={}), release)
    kept = {path.name for path in (release / 'frontend/dist/assets').iterdir() if 'OLD' in path.name}
    assert kept == {path.name for path in (previous / 'frontend/dist/assets').iterdir()}
    assert len(kept) == 8


def test_an_incomplete_build_is_refused(tmp_path):
    dist = write_build(tmp_path / 'dist')
    with pytest.raises(ValueError, match='stage'):
        build.finish_pages(dist, 'live')
    (dist / 'next.html').write_text('<html lang="zh-CN"><head></head></html>', encoding='utf-8')
    with pytest.raises(ValueError, match='entry file'):
        build.finish_pages(dist, 'trial')
    (dist / 'next.html').unlink()
    with pytest.raises(FileNotFoundError):
        build.finish_pages(dist, 'trial')
