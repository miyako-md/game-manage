"""Exercise a production cloud build with two isolated Chromium sessions.

Pass --dist PATH to the cloud build and optionally --browser PATH to Chromium.
By default all publisher requests are simulated. --live allows the public,
logged-out Star Rail pages and fixed archive artwork in the disposable browser.
Exit 1 indicates an application failure, 2 a publisher-only failure.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from playwright.sync_api import Error as BrowserError, expect, sync_playwright

from verify_draw_archive import archive_art
from game_assistant.arknights_sync import ArknightsSyncError
from verify_draw_archive_cloud import BASE, GAMES, ORIGIN, PASSWORD, ROOT, cloud, scene, test_scene
from verify_draw_archive_connection import OFFICIAL_PATH, OTHER, ROLE, TOKEN, UID, anonymous_session_frame, history


ARK = BASE + 'arknights/'
PAGES = {region: f'https://act.{host}.com{OFFICIAL_PATH}index.html?lang=zh-cn'
         for region, host in [('cn', 'mihoyo'), ('os', 'hoyolab')]}
PUBLISHERS = ('mihoyo.com', 'hoyolab.com', 'hoyoverse.com', 'hoyocdn.com')
SIGN_IN_SDKS = ('accounts.google.com', 'appleid.cdn-apple.com', 'connect.facebook.net')
# Only these public, versioned assets are needed by the anonymous login view.
FRAME_ART = {
    address.rsplit('/', 1)[0] + '/' + filename
    for address in PAGES.values()
    for filename in ('pc_bg.cd2e5c57.jpg', 'bg-t.3171ef81.png', 'empty.848a69e7.png',
                     'index-m-bg.af621822.png', 'bg-oneline.e40bc8fd.png', 'bg-full.8cd953fa.png',
                     'icon-empty.a0ab093a.png')
} | {'https://user.mihoyo.com/login-platform/img/logo2.08ebb840.png'}
PLACEHOLDER = '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450"><rect width="100%" height="100%" fill="#34485a"/></svg>'
MOCK_FRAME = '<html lang="zh-CN"><h1>跃迁记录统计</h1><p>模拟官网 · 未登录</p></html>'


class Bridge:
    """Route the HTTPS app through its real middleware and preserve browser cookies."""

    def __init__(self, client, live):
        self.client, self.live = client, live
        self.errors, self.publisher_errors, self.writes, self.frames = [], [], [], []
        self.scripts, self.session_frames, self.login_frames = {}, [], set()
        self.blocked = set()
        self.current, self.denied_scripts = {}, set()
        self.events, self.script_errors = Counter(), Counter()
        self.expected = None
        self.covers, self.images = archive_art()
        self.art = {}
        scenes = json.loads((ROOT / 'src/game_assistant/web_art.json').read_bytes())['scenes']
        self.login_art = {scenes[key]['url'] for key in ('wuwa', 'nte', 'endfield-duo')}

    def page_error(self, page, error):
        source = anonymous_session_frame(error, self.scripts.get(page, {})) if self.live else None
        if source is not None:
            self.session_frames.append(source)
            return
        stack = error.stack or ''
        if page in self.current and not error.name and error.message == 'Event' and not stack:
            self.events[self.current[page]] += 1
            return
        official = self.live and ORIGIN not in stack and any('.' + domain + '/' in stack for domain in PUBLISHERS)
        (self.publisher_errors if official else self.errors).append('pageerror: ' + (error.name or 'anonymous'))

    def observe_login(self, page):
        # Some third-party sign-in buttons reject an Event when their SDK is
        # blocked. Observe only the resource type and hostname, never form data.
        def report(source, host):
            frame = source['frame']
            if not isinstance(host, str) or (frame, host) not in self.denied_scripts:
                return
            while frame.parent_frame and frame.parent_frame != page.main_frame:
                frame = frame.parent_frame
            if frame.url.partition('#')[0] == PAGES['os']:
                self.script_errors[frame] += 1

        page.expose_binding('__qaBlockedLogin', report)
        page.add_init_script("""if (window !== top) {
            addEventListener('unhandledrejection', e => {
                const reason = e.reason
                if (reason instanceof Event && reason.type === 'error' && reason.target instanceof HTMLScriptElement)
                    window.__qaBlockedLogin(new URL(reason.target.src).hostname)
            })
        }""")

    def intercept(self, route):
        request = route.request
        url = urlsplit(request.url)
        if url.scheme + '://' + url.netloc != ORIGIN:
            return self.external(route, url)
        path = url.path
        if request.resource_type == 'image' and (path.startswith('/api/art/scene-face-')
                or self.live and path in {scene(game) for game in GAMES}):
            return route.abort()
        headers = request.all_headers()
        self.client.cookies.clear()  # Never share TestClient's session between browser contexts.
        response = self.client.request(request.method, path + ('?' + url.query if url.query else ''),
                                       headers={**headers, 'accept-encoding': 'identity'},
                                       content=request.post_data_buffer, follow_redirects=False)
        result = (path, response.status_code)
        if response.status_code >= 400 and result not in (self.expected, ('/api/identity/me', 401)):
            self.errors.append(result)
        if path.startswith(BASE):
            if TOKEN.encode() in response.content or TOKEN.encode() in (request.post_data_buffer or b''):
                self.errors.append('passport reached the browser')
            if response.is_success and (not headers.get('x-archive-user')
                                        or '__Host-ga_session=' not in headers.get('cookie', '')
                                        or 'no-store' not in response.headers.get('cache-control', '')):
                self.errors.append('missing user, session or private cache policy')
            if request.method == 'POST':
                if not headers.get('x-csrf-token') or path not in (ARK + 'connection', ARK + 'preview', ARK + 'import'):
                    self.errors.append('unexpected archive write')
                self.writes.append(path)
        outgoing = dict(response.headers)
        if 'set-cookie' in outgoing:
            outgoing['set-cookie'] = '\n'.join(response.headers.get_list('set-cookie'))
        route.fulfill(status=response.status_code, headers=outgoing, body=response.content)

    def external(self, route, url):
        req = route.request
        # Drop arbitrary cache parameters. Only the literal mapped URL goes out.
        canonical = req.url.partition('?')[0]
        frame_image = self.live and canonical in FRAME_ART and req.frame.parent_frame is not None
        if req.resource_type == 'image' and (req.url in self.images or frame_image):
            referrer = req.headers.get('referer', '')
            if (referrer and not frame_image) or ORIGIN in referrer or req.method != 'GET':
                self.errors.append('unsafe artwork request')
                return route.abort()
            if self.live:
                # Browser interception disables the regular disk cache. Reuse only
                # verified public art bytes, without response cookies or redirects.
                source = canonical if frame_image else req.url
                if source in self.art:
                    return route.fulfill(**self.art[source])
                for _ in range(2):
                    try:
                        image = route.fetch(url=source, max_redirects=0, timeout=15000)
                        kind = image.headers.get('content-type', '')
                        if image.ok and kind.startswith('image/'):
                            self.art[source] = {'body': image.body(), 'content_type': kind}
                            return route.fulfill(**self.art[source])
                        if image.status < 500:
                            break
                    except BrowserError:
                        pass
                self.publisher_errors.append('unavailable artwork: ' + url.hostname)
            return route.fulfill(content_type='image/svg+xml', body=PLACEHOLDER)
        if req.resource_type == 'image' and req.url in self.login_art:
            return route.abort()
        if req.resource_type == 'document' and req.url in PAGES.values():
            if req.method != 'GET' or 'referer' in req.headers or not req.frame.parent_frame:
                self.errors.append('unsafe official frame request')
                return route.abort()
            self.frames.append(req.url)
            if self.live:
                self.current[req.frame.page] = req.frame
                return route.continue_()
            return route.fulfill(content_type='text/html; charset=utf-8', body=MOCK_FRAME)
        # The optional live frame may load its login scripts and nested page.
        # No other remote image or top-level site request is permitted.
        if self.live and req.frame.parent_frame:
            host = url.hostname or ''
            if (req.resource_type == 'script' and req.frame.parent_frame == req.frame.page.main_frame
                    and req.frame.url.partition('#')[0] in PAGES.values()
                    and req.frame.url.startswith('https://' + url.netloc + '/')):
                self.scripts.setdefault(req.frame.page, {})[req.url] = req.frame
            if (req.resource_type != 'image' and url.scheme == 'https'
                    and any(host == domain or host.endswith('.' + domain) for domain in PUBLISHERS)):
                return route.continue_()
            self.blocked.add((req.resource_type, host))
            if req.resource_type == 'script' and host in SIGN_IN_SDKS:
                self.denied_scripts.add((req.frame, host))
            return route.abort()
        self.errors.append('unexpected external request blocked')
        return route.abort()


def button(scope, name):
    return scope.get_by_role('button', name=name, exact=True)


class Device:
    def __init__(self, browser, bridge, out, *, phone=False):
        self.bridge, self.out, self.phone = bridge, out, phone
        size = {'width': 390, 'height': 844} if phone else {'width': 1440, 'height': 960}
        self.page = page = browser.new_page(viewport=size, locale='zh-CN', reduced_motion='reduce',
                                            service_workers='block', is_mobile=phone, has_touch=phone)
        page.set_default_timeout(20000)
        page.on('pageerror', lambda error: bridge.page_error(page, error))
        if bridge.live:
            bridge.observe_login(page)
        page.context.route('**/*', bridge.intercept)
        page.context.route_web_socket('**/*', lambda ws: ws.close())
        self.main = page.get_by_role('main')
        self.ark = self.main.get_by_role('region', name='明日方舟授权管理')
        self.rail = self.main.get_by_role('region', name='官方跃迁统计', exact=True)
        self.total = self.main.locator('header dd').first
        page.goto(ORIGIN + '/#/game/arknights?tab=gacha', wait_until='domcontentloaded')

    def sign_in(self, invite=None):
        page = self.page
        if invite:
            button(page, '使用邀请码注册').click()
            page.get_by_label('邀请码', exact=True).fill(invite)
        page.get_by_label('用户名', exact=True).fill('qa_guest' if invite else 'qa_owner')
        page.get_by_label('密码', exact=True).fill(PASSWORD)
        button(page, '注册并登录' if invite else '登录').click()
        expect(page.locator('#main')).to_be_visible()
        assert any(c['name'] == '__Host-ga_session' and c['secure'] and c['httpOnly']
                   for c in page.context.cookies(ORIGIN))
        self.open_game('arknights')

    def sign_out(self):
        button(self.page, '我的').click()
        self.page.get_by_role('menuitem', name='退出登录').click()
        expect(self.page.get_by_label('用户名', exact=True)).to_be_visible()
        assert all(c['name'] != '__Host-ga_session' for c in self.page.context.cookies(ORIGIN))

    def open_game(self, game):
        name = GAMES[game][0]
        if self.phone:
            button(self.page.get_by_role('navigation', name='主导航'), '档案').click()
            self.page.get_by_role('menuitem', name=name, exact=True).click()
        else:
            self.page.get_by_role('navigation', name='页面').get_by_role('link', name=name, exact=True).click()
        expect(self.main.get_by_role('heading', level=1)).to_have_text(name)
        expect(self.main.locator('header img').first).to_have_attribute('src', self.bridge.covers[game] if self.bridge.live else scene(game))

    def snap(self, tag, focus=None):
        self.page.evaluate('document.fonts.ready')
        if self.bridge.live:
            # Playwright interception disables the normal image cache, so each
            # reload can finish rendering text before the cover is decoded.
            self.page.wait_for_function("""() => {
                const cover = document.querySelector('#main .page-head img')
                return cover && cover.complete && cover.naturalWidth > 300
            }""", timeout=25000)
            self.page.evaluate("""async () => {
                const images = document.querySelectorAll('#main .page-head img, #main ol img')
                await Promise.all(Array.from(images, img => {
                    img.loading = 'eager'
                    return img.decode()
                }))
            }""")
        if focus is None or not self.phone:
            self.page.evaluate("scrollTo({top:0,behavior:'instant'})")
        else:
            focus.evaluate("""el => scrollBy({top:el.closest('section').getBoundingClientRect().top-62,
                                              behavior:'instant'})""")
        self.page.wait_for_timeout(200)
        assert self.page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), tag
        assert TOKEN not in self.page.content()
        self.page.screenshot(path=self.out / (tag + '.png'), animations='disabled', full_page=not self.phone)
        print(tag, 'OK', flush=True)

    def profiles(self, *, owner=None, suffix='', expected=200):
        path = ARK + 'profiles' + suffix
        self.bridge.expected = (path, expected)
        try:
            code, data = self.page.evaluate("""async ([path,owner]) => {
                const me = await (await fetch('/api/identity/me')).json()
                const r = await fetch(path,{headers:{'X-Archive-User':owner ?? me.user_id}})
                return [r.status, await r.json()]
            }""", [path, owner])
            assert code == expected, (path, code)
            return data
        finally:
            self.bridge.expected = None

    def authorize(self, role, *, capture=False):
        button(self.ark, '登录授权').click()
        expect(self.ark).to_contain_text('云端服务器')
        expect(button(self.ark, '沿用本机终末地通行证')).to_have_count(0)
        if capture:
            self.snap('arknights-consent')
        button(self.ark, '森空岛扫码').click()
        qr = self.ark.get_by_role('img', name=re.compile('二维码'))
        expect(qr).to_be_visible()
        expect(qr).to_have_attribute('src', re.compile('^data:image/png;base64,'))
        if capture:
            self.snap('arknights-scan')
        expect(self.ark.get_by_role('button', name=re.compile('UID'))).to_have_count(2)
        for choice in (ROLE, OTHER):
            option = self.ark.get_by_role('button', name=re.compile(choice['uid']))
            expect(option).to_contain_text(choice['display_name'])
            expect(option).to_contain_text('官服' if choice == ROLE else 'B 服')
        assert 'passport' not in self.profiles()  # The QR scan alone must not bind a role.
        if capture:
            self.snap('arknights-roles')
        self.ark.get_by_role('button', name=re.compile(role['uid'])).click()
        self.connected(role)

    def connected(self, role):
        expect(button(self.ark, '刷新寻访记录')).to_be_enabled()
        expect(self.ark.get_by_role('heading', level=2)).to_contain_text(role['uid'])

    def note(self, text):
        expect(self.main.get_by_role('status').filter(has_text=text)).to_be_visible()

    def failed_refresh(self, remote, message, expired):
        self.bridge.expected = (ARK + 'connection', 409 if expired else 422)
        remote.side_effect = ArknightsSyncError(message, expired=expired)
        try:
            button(self.ark, '刷新寻访记录').click()
            expect(self.main.get_by_role('alert')).to_contain_text(message)
            expect(self.total).to_have_text('60')
        finally:
            remote.side_effect = None
            self.bridge.expected = None


def arknights(desktop, phone, owner, invite, remote, provider):
    writes = desktop.bridge.writes
    desktop.sign_in()
    desktop.authorize(ROLE, capture=True)
    desktop.note('已新增 50')
    expect(desktop.total).to_have_text('50')
    assert remote.await_args.args[1:] == (UID, 'official')
    desktop.page.reload(wait_until='domcontentloaded')
    desktop.connected(ROLE)
    button(desktop.ark, '刷新寻访记录').click()
    desktop.note('已是最新')
    assert writes.count(ARK + 'import') == 1
    desktop.snap('arknights-connected')

    phone.sign_in()
    phone.connected(ROLE)
    expect(phone.total).to_have_text('50')
    remote.return_value = history(60)
    button(phone.ark, '刷新寻访记录').click()
    phone.note('已新增 10')
    expect(phone.total).to_have_text('60')
    phone.snap('arknights-refreshed-phone')
    desktop.page.reload(wait_until='domcontentloaded')
    expect(desktop.total).to_have_text('60')
    assert provider.scan_start.await_count == 1 and writes.count(ARK + 'import') == 2

    desktop.sign_out()
    desktop.sign_in(invite)
    expect(button(desktop.ark, '登录授权')).to_be_enabled()
    expect(desktop.main).not_to_contain_text(UID)
    assert desktop.profiles() == {'profiles': []}
    desktop.profiles(owner=owner.user_id, expected=401)
    desktop.profiles(suffix='/' + UID, expected=404)
    remote.return_value = dict(history(10), uid=OTHER['uid'])
    desktop.authorize(OTHER)
    desktop.note('已新增 10')
    assert remote.await_args.args[1:] == (OTHER['uid'], 'bilibili')
    desktop.snap('arknights-other-user')

    phone.failed_refresh(remote, '临时查询不可用，请重试', False)
    phone.connected(ROLE)
    phone.failed_refresh(remote, '鹰角登录已失效，请重新授权明日方舟', True)
    expect(button(phone.ark, '登录授权')).to_be_enabled()
    assert 'passport' not in phone.profiles()
    phone.snap('arknights-expired-phone')
    remote.return_value = history(60)
    phone.authorize(ROLE)
    phone.note('已是最新')
    button(phone.ark, '解除').click()
    button(phone.ark, '确认解除').click()
    expect(button(phone.ark, '登录授权')).to_be_enabled()
    phone.page.reload(wait_until='domcontentloaded')
    expect(phone.total).to_have_text('60')
    assert 'passport' not in phone.profiles()
    phone.snap('arknights-disconnected-phone')
    desktop.page.reload(wait_until='domcontentloaded')
    desktop.connected(OTHER)
    expect(desktop.total).to_have_text('10')
    assert writes.count(ARK + 'import') == 3 and provider.scan_start.await_count == 3
    desktop.sign_out()
    desktop.sign_in()
    expect(desktop.total).to_have_text('60')
    expect(button(desktop.ark, '登录授权')).to_be_enabled()
    expect(desktop.main).not_to_contain_text(OTHER['uid'])


def website_passport(desktop, phone, client, owner, remote, provider):
    """Only an explicitly selected, still-active website grant may be reused."""
    accounts = client.app.state.accounts
    original = {'uid': 'fixture-site-account', 'role_id': '900001', 'server_id': '1',
                'channel': 'official', 'nickname': '演示管理员', 'hg_token': TOKEN}
    source = client.portal.call(accounts.save_verified, owner, 'hypergryph', original)
    desktop.page.reload(wait_until='domcontentloaded')
    button(desktop.ark, '登录授权').click()
    button(desktop.ark, '沿用本站终末地授权').click()
    option = desktop.ark.get_by_role('button', name=re.compile('900001'))
    expect(option).to_be_visible()
    desktop.snap('arknights-endfield-source')
    option.click()
    desktop.ark.get_by_role('button', name=re.compile(UID)).click()
    desktop.note('已是最新')
    desktop.connected(ROLE)
    assert desktop.profiles()['passport']['connection']['source'] == 'endfield'
    before = remote.await_count
    phone.page.reload(wait_until='domcontentloaded')
    phone.connected(ROLE)
    expect(phone.ark).to_contain_text('沿用本站终末地授权')
    with phone.page.expect_response(lambda r: r.url == ORIGIN + ARK + 'profiles/' + UID):
        button(phone.main, '更新显示').click()
    expect(button(phone.ark, '刷新寻访记录')).to_be_enabled()
    assert remote.await_count == before
    button(phone.ark, '刷新寻访记录').click()
    phone.note('已是最新')
    assert remote.await_count == before + 1 and provider.scan_start.await_count == 3
    phone.snap('arknights-endfield-phone')
    assert not phone.bridge.errors, phone.bridge.errors
    client.portal.call(accounts.revoke, owner, source['account_id'])
    # A second tab still displays the old connection. Its next click must be
    # rejected before contacting Hypergryph, but the 60 stored rows survive.
    phone.bridge.expected = (ARK + 'connection', 409)
    try:
        button(phone.ark, '刷新寻访记录').click()
        expect(button(phone.ark, '重新授权')).to_be_enabled()
        expect(phone.total).to_have_text('60')
    finally:
        phone.bridge.expected = None
    phone.page.reload(wait_until='domcontentloaded')
    expect(button(phone.ark, '重新授权')).to_be_enabled()
    desktop.page.reload(wait_until='domcontentloaded')
    expect(button(desktop.ark, '重新授权')).to_be_enabled()
    expect(button(desktop.ark, '刷新寻访记录')).to_have_count(0)
    expect(desktop.total).to_have_text('60')
    assert remote.await_count == before + 1
    button(desktop.ark, '解除').click()
    button(desktop.ark, '确认解除').click()
    expect(button(desktop.ark, '登录授权')).to_be_enabled()
    assert 'passport' not in desktop.profiles()


def star_rail(device):
    bridge, panel = device.bridge, device.rail
    before = len(bridge.frames)
    device.open_game('star_rail')
    frame = panel.locator('iframe')
    expect(button(panel, '打开官方统计')).to_be_enabled()
    expect(button(panel, '本机连接')).to_have_count(0)
    expect(frame).to_have_count(0)
    assert len(bridge.frames) == before
    assert device.page.evaluate("localStorage.getItem('game-manager:warp-region')") is None
    for region, address in PAGES.items():
        for refresh in (False, True):
            old = frame.element_handle() if refresh else None
            with device.page.expect_request(lambda r: r.url == address and r.resource_type == 'document'):
                if refresh:
                    button(panel, '刷新跃迁统计').click()
                elif region == 'cn':
                    button(panel, '打开官方统计').click()
                else:
                    panel.get_by_label('官方跃迁统计区服').select_option('os')
            if old:
                old.wait_for_element_state('hidden')
            expect(frame).to_have_attribute('src', address)
            expect(frame).to_have_attribute('referrerpolicy', 'no-referrer')
            sandbox = set((frame.get_attribute('sandbox') or '').split())
            assert 'allow-scripts' in sandbox and not any(flag.startswith('allow-top-navigation') for flag in sandbox)
            link = panel.get_by_role('link', name='在新标签打开官方页')
            expect(link).to_have_attribute('href', address)
            assert {'noopener', 'noreferrer'} <= set(link.get_attribute('rel').split())
            try:
                expect(frame.content_frame.locator('body')).to_contain_text('跃迁记录统计', timeout=15000)
                if bridge.live:
                    login = frame.content_frame.locator('iframe').first
                    expect(login).to_be_visible(timeout=30000)
                    expect(login.content_frame.locator('body')).to_contain_text('登录', timeout=30000)
                    expect(login.content_frame.get_by_role('textbox').first).to_be_editable(timeout=15000)
                    bridge.login_frames.add(frame.element_handle().content_frame())
            except (AssertionError, BrowserError):
                if not bridge.live:
                    raise
                bridge.publisher_errors.append(f'{region} login unavailable on ' + ('refresh' if refresh else 'open'))
        assert frame.evaluate("""el => {
            const r=el.getBoundingClientRect(), parent=el.parentElement.getBoundingClientRect()
            return el.clientWidth>=499 && r.width<=parent.width+1 && r.left>=parent.left-1
        }""")
        device.snap('star_rail-' + region + ('-phone' if device.phone else ''), frame)
    button(panel, '收起').click()
    expect(frame).to_have_count(0)
    bridge.current.pop(device.page, None)
    assert device.page.evaluate("localStorage.getItem('game-manager:warp-region')") is None
    assert bridge.frames[before:] == [url for url in PAGES.values() for _ in range(2)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--browser')
    parser.add_argument('--dist', type=Path, default=ROOT / 'frontend/dist')
    parser.add_argument('--out', type=Path, default=ROOT / 'data/web-connected')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    expect.set_options(timeout=20000)
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        app = cloud(Path(temp), args.dist)
        owner = app.state.identity.bootstrap_admin('qa_owner', PASSWORD)
        invite = app.state.identity.create_invite(owner)
        provider = app.state.archive_passport.provider
        provider.scan_start = AsyncMock(return_value=('synthetic-scan', 'hypergryph://scan_login?demo=fixture'))
        provider.scan_state = AsyncMock(return_value=('confirmed', 'synthetic-code'))
        provider.scan_token = AsyncMock(return_value=TOKEN)
        with TestClient(app, base_url=ORIGIN) as client, \
                patch('game_assistant.archive_passport.arknights_history', return_value=history(50)) as remote, \
                patch('game_assistant.archive_passport.arknights_roles', return_value=[ROLE, OTHER]), \
                patch('game_assistant.web_art._download', test_scene), \
                patch('socket.getaddrinfo', side_effect=AssertionError('DNS disabled')), \
                patch('socket.socket.connect', side_effect=AssertionError('Network disabled')):
            bridge = Bridge(client, args.live)
            browser = pw.chromium.launch(executable_path=args.browser, headless=True)
            try:
                desktop = Device(browser, bridge, args.out)
                phone = Device(browser, bridge, args.out, phone=True)
                arknights(desktop, phone, owner, invite, remote, provider)
                website_passport(desktop, phone, client, owner, remote, provider)
                star_rail(desktop)
                star_rail(phone)
                if any(frame not in bridge.login_frames for frame in bridge.session_frames):
                    bridge.publisher_errors.append('SessionNotReady without verified login view')
                if bridge.events != bridge.script_errors or not bridge.events.keys() <= bridge.login_frames:
                    bridge.errors.append('unattributed browser Event')
                assert not bridge.errors, bridge.errors
            except Exception as exc:
                if not bridge.errors:
                    bridge.errors.append(type(exc).__name__)
                raise
            finally:
                browser.close()
                result = {'mode': 'live' if args.live else 'simulated',
                          'application_errors': bridge.errors, 'publisher_errors': bridge.publisher_errors,
                          'official_login_views': len(bridge.login_frames),
                          'signed_out_events': len(bridge.session_frames),
                          'anonymous_events': bridge.events.total(), 'blocked_login_events': bridge.script_errors.total(),
                          'blocked_frame_resources': sorted(bridge.blocked),
                          'imports': bridge.writes.count(ARK + 'import'), 'frame_loads': len(bridge.frames)}
                report = json.dumps(result, ensure_ascii=False, indent=2)
                (args.out / 'report.json').write_text(report + '\n', encoding='utf-8')
                print(report, flush=True)
            return 2 if bridge.publisher_errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
