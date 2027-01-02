"""The site's official pictures: only listed names, only signed-in users, one download each."""
import asyncio
from io import BytesIO

from PIL import Image
import pytest

from game_assistant import web_art
from tests.test_identity import identity, register


ARCHIVE_SCENES = ('scene-arknights', 'scene-star_rail', 'scene-face-arknights', 'scene-face-star_rail')


def source(size=(1200, 1200), mode='RGBA', kind='PNG'):
    out = BytesIO()
    Image.new(mode, size, (200, 30, 30, 120) if mode == 'RGBA' else 'red').save(out, kind)
    return out.getvalue()


def art(tmp_path, monkeypatch, download):
    monkeypatch.setattr(web_art, '_download', download)
    return web_art.WebArt(tmp_path / 'web-art')


def test_the_list_is_complete_and_points_at_the_publishers():
    from urllib.parse import urlsplit
    assert len(web_art.NAMES) > 200
    for name, (address, plan) in web_art.NAMES.items():
        assert urlsplit(address).scheme == 'https' and urlsplit(address).hostname in web_art.HOSTS, name
        assert 0 < plan['width'] <= 1600
    newest = web_art.MANIFEST['wuwa']['roles'][web_art.MANIFEST['wuwa']['newest']]
    assert 'wuwa-full-' + newest['id'] in web_art.NAMES


@pytest.mark.parametrize('address', [
    'https://yh.wanmei.com/a.jpg',
    web_art.NAMES['scene-star_rail'][0],
    web_art.NAMES['scene-face-arknights'][0],
    web_art.NAMES['scene-face-star_rail'][0],
])
def test_the_qq_pictures_do_not_get_the_new_hosts(address):
    from game_assistant.qq.assets import safe_public_url
    assert safe_public_url(address) is None
    assert safe_public_url(address, hosts=web_art.HOSTS) == address
    assert safe_public_url(address + '?extra=1', hosts=web_art.HOSTS) is None


async def test_archive_scenes_are_only_fetched_on_request(tmp_path, monkeypatch):
    from game_assistant.qq.assets import safe_public_url
    assert web_art.ON_DEMAND == set(ARCHIVE_SCENES)
    calls = []

    async def download(address, **options):
        assert safe_public_url(address, hosts=options['hosts']) == address
        calls.append(address)
        return source((64, 64))

    monkeypatch.setattr(web_art, '_download', download)
    names = {name: web_art.NAMES[name] for name in (*ARCHIVE_SCENES, 'scene-endfield')}
    pictures = web_art.WebArt(tmp_path / 'art', names=names)
    pictures.start_prewarm(delay=0, pause=0)
    await pictures._prewarm
    assert calls == [names['scene-endfield'][0]]
    for name in ARCHIVE_SCENES:
        assert not pictures.kept(name)
        first, second = await asyncio.gather(pictures.get(name), pictures.get(name))
        assert first == second == pictures.kept(name)
        assert pictures.read(name)
        assert calls.count(names[name][0]) == 1
    assert len(calls) == 5
    await pictures.aclose()

    # A server restart retains previously viewed official artwork.
    restarted = web_art.WebArt(tmp_path / 'art', names=names)
    restarted.start_prewarm(delay=0, pause=0)
    await restarted._prewarm
    assert all(restarted.kept(name) for name in names)
    assert len(calls) == 5
    await restarted.aclose()


@pytest.mark.parametrize('name', ['wuwa-card-anna', 'nte-card-xun', 'nte-poster-nanally', 'scene-endfield-figure'])
def test_a_picture_is_cropped_and_kept(tmp_path, monkeypatch, name):
    calls = []

    async def download(address, **options):
        calls.append((address, options['hosts']))
        return source((1200, 1200)) if name.startswith('wuwa') else source((1920, 1080), 'RGB', 'JPEG')
    pictures = art(tmp_path, monkeypatch, download)

    async def run():
        # Several visitors at once share one download, and later ones read the file.
        first = await asyncio.gather(*(pictures.get(name) for _ in range(5)))
        return first + [await pictures.get(name)]
    paths = asyncio.run(run())
    assert len(calls) == 1 and calls[0] == (web_art.NAMES[name][0], web_art.HOSTS)
    assert len(set(paths)) == 1
    with Image.open(paths[0]) as image:
        assert image.format == 'WEBP' and image.width == web_art.NAMES[name][1]['width']
        assert image.mode == ('RGBA' if name.startswith('wuwa') else 'RGB')
    assert [path.name for path in (tmp_path / 'web-art').iterdir()] == [paths[0].name]


def test_a_failure_is_not_kept_and_not_repeated_at_once(tmp_path, monkeypatch):
    calls = []

    async def download(address, **options):
        calls.append(address)
        raise ValueError('qq_asset_http_status')
    pictures = art(tmp_path, monkeypatch, download)

    async def run():
        return await pictures.get('wuwa-card-anna'), await pictures.get('wuwa-card-anna')
    assert asyncio.run(run()) == (None, None)
    assert len(calls) == 1 and not (tmp_path / 'web-art').exists()


def test_a_page_that_is_not_a_picture_is_refused(tmp_path, monkeypatch):
    async def download(address, **options):
        return b'<html>moved</html>'
    assert asyncio.run(art(tmp_path, monkeypatch, download).get('scene-nte')) is None


def test_prewarm_fills_the_gaps_and_removes_what_is_no_longer_listed(tmp_path, monkeypatch):
    async def download(address, **options):
        return source((1200, 1200))
    monkeypatch.setattr(web_art, '_download', download)
    folder = tmp_path / 'web-art'
    folder.mkdir()
    old, other = folder / 'wuwa-card-anna-000000000000.webp', folder / 'notes.txt'
    old.write_bytes(b'old')
    other.write_text('not ours')
    names = {name: web_art.NAMES[name] for name in ('wuwa-card-anna', 'wuwa-smoke-anna')}
    pictures = web_art.WebArt(folder, names=names)

    async def run():
        pictures.start_prewarm(delay=0, pause=0)
        await pictures._prewarm
        await pictures.aclose()
    asyncio.run(run())
    assert not old.exists() and other.exists()
    assert all(pictures.file(name).is_file() for name in names)


def test_only_signed_in_users_and_only_listed_names(identity, tmp_path, monkeypatch):
    client, asked = identity[3], []

    async def download(address, **options):
        asked.append(address)
        return source()
    monkeypatch.setattr(web_art, '_download', download)
    web_art.install_web_art(client.app, tmp_path / 'web-art')
    assert client.get('/api/art/wuwa-card-anna.webp').status_code == 401
    assert not asked
    register(identity)
    answer = client.get('/api/art/wuwa-card-anna.webp')
    assert answer.status_code == 200 and answer.headers['content-type'] == 'image/webp'
    # The browser may keep it, a shared cache may not.
    assert answer.headers['cache-control'] == 'private, max-age=604800'
    for name in ('nobody', 'https:%2F%2Fexample.com%2Fa', '..%2F..%2Fidentity'):
        missing = client.get(f'/api/art/{name}.webp')
        assert missing.status_code == 404 and missing.headers['cache-control'] == 'no-store'
    assert len(asked) == 1


def test_a_failed_picture_is_not_cached_by_the_browser(identity, tmp_path, monkeypatch):
    async def download(address, **options):
        raise OSError('offline')
    monkeypatch.setattr(web_art, '_download', download)
    web_art.install_web_art(identity[3].app, tmp_path / 'web-art')
    register(identity)
    answer = identity[3].get('/api/art/wuwa-card-anna.webp')
    assert answer.status_code == 503 and answer.headers['cache-control'] == 'no-store'


def test_a_flat_picture_keeps_its_colours_where_the_publisher_fades_it_out():
    plan = web_art.NAMES['scene-event-endfield-1d7-fungi'][1]
    with Image.open(BytesIO(web_art.draw(source((1920, 897)), plan))) as image:
        assert image.mode == 'RGB' and image.width == 1200
        assert all(abs(a - b) < 12 for a, b in zip(image.getpixel((5, 5)), (200, 30, 30)))
