"""Check a cloud build with a real, temporary FastAPI session in headless Chromium.

Run scripts/cloud/build_frontend.py --frontend frontend first. The qq-render
extra supplies Playwright. Pass --browser for a locally installed Chromium.
All identities, cookies, data and browser storage are disposable.
"""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from PIL import Image
from playwright.sync_api import expect, sync_playwright

from verify_draw_archive import archive_art
from game_assistant.cloud_app import create_cloud_app
from game_assistant.cloud_web_ui import install_cloud_ui
from game_assistant.config import Settings

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://archive-qa.invalid'
BASE = '/api/draw-archive/'
GAMES = {
    'arknights': ('明日方舟', '10000001', 10),
    'star_rail': ('崩坏：星穹铁道', '100000002', 6),
}
PASSWORD = 'Synthetic-archive-qa-01'


class FixtureSettings(Settings):
    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, **kwargs):
        # An operator's GA_* variables must never enter the fixture.
        return (init_settings,)


def cloud(root, dist):
    key = root / 'fixture.key'
    key.write_bytes(os.urandom(32))
    key.chmod(0o600)
    settings = FixtureSettings(
        cloud_db_path=str(root / 'identity.db'), db_path=str(root / 'unused.db'),
        cloud_data_root=str(root / 'data'), cloud_credentials_key_path=str(key),
        cloud_accounts_enabled=True, cloud_allowed_origins=[ORIGIN], bilibili_sources={},
    )
    app = create_cloud_app(settings, start_scheduler=False)
    install_cloud_ui(app, dist)
    return app


def scene(game):
    return '/api/art/scene-' + game + '.webp'


async def test_scene(address, **_):
    # Exercise the real authenticated WebArt route and its cache entirely offline.
    output = BytesIO()
    Image.new('RGB', (800, 450), '#34485a').save(output, 'PNG')
    return output.getvalue()


def verify(page, client, invitation, out, official_images=False):
    errors, writes, expected = [], [], set()
    # The unrelated games' sign-in illustrations come from their publishers.
    # Exercise their normal image fallback without asking those publishers.
    scenes = json.loads((ROOT / 'src' / 'game_assistant' / 'web_art.json').read_bytes())['scenes']
    sign_in_art = {scenes[name]['url'] for name in ('wuwa', 'nte', 'endfield-duo')}
    covers, images = archive_art()
    game_faces = {'/api/art/scene-face-' + name + '.webp' for name in ('wuthering_waves', 'nte', 'endfield')}
    if official_images:
        # Exercise publisher fallback separately from the offline cache path.
        game_faces.update(scene(prefix + name) for name in GAMES for prefix in ('', 'face-'))
    page.on('pageerror', lambda error: errors.append(('pageerror', error.name)))
    page.set_default_timeout(15000)
    expect.set_options(timeout=15000)

    def intercept(route):
        request = route.request
        url = urlsplit(request.url)
        if url.scheme + '://' + url.netloc != ORIGIN:
            if request.url in images and request.resource_type == 'image':
                assert 'referer' not in request.headers
                if official_images:
                    return route.continue_()
                return route.fulfill(content_type='image/svg+xml', body='<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"/>')
            if request.resource_type != 'image' or request.url not in sign_in_art:
                errors.append('unexpected external request blocked')
            return route.abort()
        path = url.path
        if path in game_faces and request.resource_type == 'image':
            return route.abort()
        target = path + ('?' + url.query if url.query else '')
        headers = request.all_headers()
        # The browser must send its own cookie, including after logout.
        client.cookies.clear()
        response = client.request(request.method, target, headers={**headers, 'accept-encoding': 'identity'},
                                  content=request.post_data_buffer, follow_redirects=False)
        result = (request.method, path, response.status_code)
        if response.status_code >= 400 and result not in expected and result != ('GET', '/api/identity/me', 401):
            errors.append(result)
        if path.startswith(BASE) and result not in expected:
            if (not headers.get('x-archive-user') or '__Host-ga_session=' not in headers.get('cookie', '')
                    or 'no-store' not in response.headers.get('cache-control', '')):
                errors.append(('missing page user, session or private cache policy', path))
            if request.method == 'POST':
                if not headers.get('x-csrf-token') or path.endswith('/link'):
                    errors.append(('unexpected archive write', path))
                writes.append(path)
        outgoing = dict(response.headers)
        # Login sets the secure session and expires the pre-auth cookie separately.
        if 'set-cookie' in outgoing:
            outgoing['set-cookie'] = '\n'.join(response.headers.get_list('set-cookie'))
        route.fulfill(status=response.status_code, headers=outgoing, body=response.content)

    page.context.route('**/*', intercept)
    page.context.route_web_socket('**/*', lambda ws: ws.close())
    board = page.locator('#main')
    side = page.locator('[data-slot=side-bar]')
    total = board.locator('header dd').first
    choose_file = board.locator('input[type=file][accept*="json"]')

    def probe(path, status, method='GET', owner=None):
        expected.add((method, path, status))
        try:
            code, body = page.evaluate("""async ([path, method, owner]) => {
              const me = await fetch('/api/identity/me')
              const user = me.ok ? (await me.json()).user_id : ''
              const response = await fetch(path, {method,headers:{'X-Archive-User':owner ?? user}})
              return [response.status, await response.json()]
            }""", [path, method, owner])
            assert code == status, (method, path, code)
            return body
        finally:
            expected.clear()

    def button(name):
        return board.get_by_role('button', name=name, exact=True)

    def tab(name):
        board.get_by_role('link', name=name, exact=True).click()

    def viewport(width=1366, theme='light'):
        page.set_viewport_size({'width': width, 'height': 900 if width > 768 else 844})
        page.emulate_media(color_scheme=theme)

    def snap(name, top=True):
        page.wait_for_function('document.querySelector("#main header img")?.naturalWidth > 0')
        page.evaluate('document.fonts.ready')
        if official_images:
            page.evaluate("""async () => {
                const cards = [...document.querySelectorAll('#main ol img')].filter(i => i.offsetWidth > 0)
                await Promise.all(cards.map(i => { i.loading='eager'; return i.decode() }))
            }""")
        if top:
            page.evaluate("scrollTo({top:0,behavior:'instant'})")
        page.wait_for_timeout(180)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), name
        page.screenshot(path=out / (name + '.png'), animations='disabled', full_page=page.viewport_size['width'] > 768)
        print(name, 'OK', flush=True)

    def sign_in(username, invite=None):
        if invite:
            page.get_by_role('button', name='使用邀请码注册').click()
            page.locator('#sign-in-invite').fill(invite)
        page.locator('#sign-in-name').fill(username)
        page.locator('#sign-in-password').fill(PASSWORD)
        page.locator('form button[type=submit]').click()
        expect(board).to_be_visible()
        assert any(c['name'] == '__Host-ga_session' and c['httpOnly'] and c['secure']
                   for c in page.context.cookies(ORIGIN))

    def sign_out():
        viewport()
        side.get_by_role('button', name='我的', exact=True).click()
        page.get_by_role('menuitem', name='退出登录').click()
        expect(page.locator('#sign-in-name')).to_be_visible()
        assert all(c['name'] != '__Host-ga_session' for c in page.context.cookies(ORIGIN))
        probe(BASE + 'arknights/profiles', 401)

    def open_game(game, mobile=False):
        name = GAMES[game][0]
        if mobile:
            viewport(390, 'dark')
            page.get_by_role('navigation', name='主导航').get_by_role('button', name='档案').click()
            item = page.get_by_role('menuitem', name=name, exact=True)
            expect(item).to_be_visible()
            snap('mobile-archive-menu', top=False)
            item.click()
        else:
            side.get_by_role('link', name=name, exact=True).click()
        expect(board.locator('h1')).to_have_text(name)
        expect(board.locator('header img').first).to_have_attribute('src', covers[game] if official_images else scene(game))
        if official_images:
            board.locator('header img').first.evaluate('el=>el.decode()',timeout=30000)

    page.goto(ORIGIN + '/#/game/arknights?tab=gacha', wait_until='domcontentloaded')
    expect(page.locator('#sign-in-name')).to_be_visible()
    assert page.evaluate("""async () => {
        const r=await fetch('/arknights-history.user.js')
        return r.ok && (await r.text()).startsWith('// ==UserScript==')
    }""")
    probe(BASE + 'arknights/profiles', 401)
    sign_in('qa_owner')
    first_user = probe('/api/identity/me', 200)['user_id']
    assert probe(BASE + 'arknights/preview', 403, 'POST')['detail'] == 'csrf_required'
    probe(BASE + 'star_rail/link', 404, 'POST')
    print('Cloud session, auth required, CSRF required, no link endpoint OK', flush=True)

    for game, (_, uid, count) in GAMES.items():
        rail = game == 'star_rail'
        prefix = BASE + game + '/'
        open_game(game, mobile=rail)
        expect(button('查看演示')).to_be_enabled()
        snap(game + '-empty')
        previous = len(writes)
        button('查看演示').click()
        expect(total).to_have_text('549')
        viewport(1366, 'dark' if rail else 'light')
        expect(board.locator('svg[width="192"]')).to_be_visible()
        expect(board.locator('ol img').first).to_be_visible()
        snap(game + '-demo')
        board.locator('summary').filter(has_text='分池统计').click()
        expect(board.get_by_label('统计的月份')).to_be_visible()
        board.get_by_label('统计的月份').click()
        page.get_by_role('option', name='2026-07').click()
        expect(board.get_by_text('当月抽数')).to_be_visible()
        board.locator('summary').filter(has_text='分池统计').click()
        viewport(390, 'light' if rail else 'dark')
        snap(game + '-phone')
        board.locator('ol img').first.scroll_into_view_if_needed()
        snap(game + '-cards-phone', top=False)
        for width in (320, 360, 412, 768, 1024, 1536):
            viewport(width, 'dark' if rail else 'light')
            snap(game + '-demo-' + str(width))
            strip = board.get_by_role('navigation').locator('ul').first
            assert strip.evaluate('el=>el.scrollWidth<=el.clientWidth+1'), (game, width, 'tab overflow')
            assert board.locator('h1').evaluate('el=>el.scrollWidth<=el.clientWidth+1')
        viewport(390, 'light' if rail else 'dark')
        if rail:
            confirmed = board.get_by_label('确认记录连续')
            confirmed.click()
            expect(board.get_by_text('保底上限 90 抽')).to_be_visible()
            board.get_by_label('这一轮的卡池').click()
            page.get_by_role('option', name='光锥活动跃迁').click()
            expect(confirmed).not_to_be_checked()
            expect(board.get_by_text('保底上限 90 抽')).to_have_count(0)
            confirmed.click()
            expect(board.get_by_text('保底上限 80 抽')).to_be_visible()
            viewport(1366, 'dark')
            snap(game + '-cones')
            viewport(390, 'light')
        tab('逐抽明细')
        button('下一页').click()
        expect(board.locator('footer')).to_contain_text('2 /')
        board.get_by_role('searchbox').fill('希儿' if rail else '银灰')
        expect(board.locator('tbody tr')).to_have_count(1)
        tab('攒抽规划')
        expect(board.get_by_label('目标抽数')).to_be_disabled()
        tab('导入与备份')
        expect(choose_file).to_have_count(0)
        button('退出演示').click()
        expect(choose_file).to_have_count(1)
        assert len(writes) == previous
        viewport()
        snap(game + '-import')
        choose_file.set_input_files(ROOT / 'examples' / 'draw-archive' / (game + '.json'))
        if rail:
            board.get_by_label('导入 UID').select_option(uid)
            button('预览记录').click()
        expect(board.locator('section[aria-live=polite] dd').first).to_have_text(str(count))
        assert probe(prefix + 'profiles', 200) == {'profiles': []}
        snap(game + '-preview')
        button('确认导入').click()
        expect(total).to_have_text(str(count))
        expect(board.locator('.page-head')).to_contain_text(uid)
        snap(game + '-saved')
        tab('攒抽规划')
        board.get_by_label('目标名称').fill('下一期活动')
        board.get_by_label('星琼' if rail else '合成玉', exact=True).fill('24000')
        button('保存规划').click()
        expect(board.get_by_text('规划已保存')).to_be_visible()
        page.reload(wait_until='domcontentloaded')
        expect(total).to_have_text(str(count))
        expect(board.get_by_label('目标名称')).to_have_value('下一期活动')
        snap(game + '-plan')
        tab('导入与备份')
        if rail:
            with page.expect_download() as uigf:
                button('导出 UIGF').click()
            rows = json.loads(uigf.value.path().read_bytes())['hkrpg']
            assert len(rows) == 1 and rows[0]['uid'] == uid and len(rows[0]['list']) == count
        with page.expect_download() as saved:
            button('导出通用备份').click()
        data = saved.value.path().read_bytes()
        profile = json.loads(data)
        assert profile['uid'] == uid and len(profile['records']) == count and profile['plan']['currency'] == 24000
        choose_file.set_input_files({'name': 'backup.json', 'mimeType': 'application/json', 'buffer': data})
        expect(board.get_by_text('没有新增记录，无需重复导入。')).to_be_visible()
        expect(button('确认导入')).to_be_disabled()
        button('移除文件').click()
        assert writes[previous:] == [prefix + part for part in ('preview', 'import', 'plan', 'preview')]
        print(game, 'demo, import, save, reload, export, duplicate OK', flush=True)

    # A new user on the same device must not inherit either archive or budget.
    sign_out()
    sign_in('qa_guest', invitation)
    probe(BASE + 'arknights/profiles', 401, owner=first_user)
    for game, (_, uid, _) in GAMES.items():
        open_game(game)
        expect(button('查看演示')).to_be_visible()
        assert probe(BASE + game + '/profiles', 200) == {'profiles': []}
        probe(BASE + game + '/profiles/' + uid, 404)
    tab('导入与备份')
    button('截图与补录').click()
    board.get_by_label('补录 UID').fill(GAMES['star_rail'][1])
    board.get_by_label('逐抽记录').fill('2026-06-20 12:00:00 4 丹恒')
    button('预览记录').click()
    button('确认导入').click()
    expect(total).to_have_text('1')
    snap('star_rail-other-user')
    tab('导入与备份')
    button('删除档案').click()
    page.get_by_role('alertdialog').get_by_role('button', name='确认删除').click()
    expect(board.get_by_text('已删除这个 UID 的记录和规划')).to_be_visible()
    sign_out()
    sign_in('qa_owner')
    for game, (_, uid, count) in GAMES.items():
        open_game(game)
        expect(total).to_have_text(str(count))
        profile = probe(BASE + game + '/profiles/' + uid, 200)
        assert len(profile['records']) == count and profile['plan']['currency'] == 24000
    assert not errors, errors
    print('User isolation, same-UID manual import and deletion OK', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser')
    parser.add_argument('--official-images',action='store_true',help='Allow fixed image URLs in the two official catalogs')
    parser.add_argument('--dist', type=Path, default=ROOT / 'frontend' / 'dist')
    parser.add_argument('--out', type=Path, default=ROOT / 'data' / 'archive-cloud-production')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        app = cloud(Path(temp), args.dist)
        owner = app.state.identity.bootstrap_admin('qa_owner', PASSWORD)
        invite = app.state.identity.create_invite(owner)
        with TestClient(app, base_url=ORIGIN) as client:
            browser = pw.chromium.launch(executable_path=args.browser, headless=True)
            page = browser.new_page(reduced_motion='reduce', locale='zh-CN', service_workers='block')
            try:
                with patch('game_assistant.web_art._download', test_scene), \
                     patch('socket.getaddrinfo', side_effect=AssertionError('DNS disabled')), \
                     patch('socket.socket.connect', side_effect=AssertionError('Network disabled')):
                    verify(page, client, invite, args.out, args.official_images)
            finally:
                browser.close()


if __name__ == '__main__':
    main()
