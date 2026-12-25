"""Cloud frontend build wrapper; npm itself is replaced."""
from types import SimpleNamespace

import pytest

from game_assistant.cloud_web_ui import validate_dist
from game_assistant.system_update_worker import LinuxPlatform
from scripts.cloud import build_frontend as build


def write_build(dist, tag='A'):
    """What the two npm builds leave behind for the site: its page, with a lazily loaded chunk."""
    (dist / 'assets').mkdir(parents=True, exist_ok=True)
    (dist / 'next.html').write_text('<!doctype html>\n<html lang="zh-CN">\n  <head>\n    <title>site</title>\n'
                                    f'    <script type="module" crossorigin src="/assets/web-main-{tag}.js"></script>\n'
                                    f'    <link rel="stylesheet" crossorigin href="/assets/web-main-{tag}.css">\n  </head></html>\n', encoding='utf-8')
    (dist / f'assets/web-main-{tag}.js').write_text(f'import("./web-Page-{tag}.js")', encoding='utf-8')
    (dist / f'assets/web-main-{tag}.css').write_text(f'@font-face{{src:url(/assets/web-font-{tag}.woff2)}}', encoding='utf-8')
    (dist / f'assets/web-Page-{tag}.js').write_text('', encoding='utf-8')
    (dist / f'assets/web-font-{tag}.woff2').write_text('', encoding='utf-8')
    return dist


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
        if command[-1] == failing: write_build(cwd / 'dist')
        return SimpleNamespace(returncode=134 if command[-1] == failing else 0)

    monkeypatch.setattr(build.subprocess, 'run', run)
    assert build.main(['--frontend', str(tmp_path)]) == 134
    assert calls[-1] == failing
    assert build.CLOUD_MARK not in (tmp_path / 'dist/next.html').read_text(encoding='utf-8')
    assert not (tmp_path / 'dist/index.html').exists()


def test_every_address_answers_with_the_same_marked_page(tmp_path):
    dist = write_build(tmp_path / 'dist')
    assert build.finish_pages(dist) == ['classic.html', 'index.html', 'next.html']
    pages = {path.name: path.read_bytes() for path in dist.glob('*.html')}
    assert sorted(pages) == ['classic.html', 'index.html', 'next.html']
    assert len(set(pages.values())) == 1
    assert pages['index.html'].decode().count(build.CLOUD_MARK) == 1
    assert b'\r' not in pages['index.html']
    validate_dist(dist)


def write_two_interfaces(dist):
    """The release before this layout: index.html names the entry files of the former interface at /classic.html."""
    write_build(dist, 'OLD')
    page = (dist / 'next.html').read_text(encoding='utf-8')
    (dist / 'index.html').write_text(page.replace('</head>', '  <meta name="companion-assets" content="main-OLD.css main-OLD.js" />\n  </head>'), encoding='utf-8')
    (dist / 'classic.html').write_text(page.replace('web-main', 'main'), encoding='utf-8')
    (dist / 'assets/main-OLD.js').write_text('import("./Page-OLD.js")', encoding='utf-8')
    (dist / 'assets/main-OLD.css').write_text('', encoding='utf-8')
    (dist / 'assets/Page-OLD.js').write_text('', encoding='utf-8')


@pytest.mark.parametrize('two_interfaces,files', [(True, 7), (False, 4)])
def test_an_update_keeps_every_file_open_tabs_can_still_request(tmp_path, two_interfaces, files):
    previous, release = tmp_path / 'previous', tmp_path / 'release'
    if two_interfaces:
        write_two_interfaces(previous / 'frontend/dist')
    else:
        build.finish_pages(write_build(previous / 'frontend/dist', 'OLD'))
    build.finish_pages(write_build(release / 'frontend/dist', 'NEW'))
    LinuxPlatform.retain_render_assets(SimpleNamespace(previous=previous, runtime_data={}), release)
    kept = {path.name for path in (release / 'frontend/dist/assets').iterdir() if 'OLD' in path.name}
    assert kept == {path.name for path in (previous / 'frontend/dist/assets').iterdir()}
    assert len(kept) == files


def test_an_incomplete_build_is_refused(tmp_path):
    dist = write_build(tmp_path / 'dist')
    (dist / 'next.html').write_text('<html lang="zh-CN"><head></head></html>', encoding='utf-8')
    with pytest.raises(ValueError, match='entry file'):
        build.finish_pages(dist)
    (dist / 'next.html').write_text('<title>no page</title>', encoding='utf-8')
    with pytest.raises(ValueError, match='head element'):
        build.finish_pages(dist)
    (dist / 'next.html').unlink()
    with pytest.raises(FileNotFoundError):
        build.finish_pages(dist)
