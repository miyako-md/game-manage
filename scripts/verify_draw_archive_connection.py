"""Exercise the Windows UI and actual archive endpoints with synthetic grants.

Optional --public loads the two official (logged-out) warp views and fixed image
URLs in a disposable browser. No personal data, game account or token needed.
"""
import argparse
from contextlib import closing
from functools import partial
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect

from game_assistant.api import create_app
from game_assistant.arknights_sync import ArknightsSyncError
from game_assistant.web_ui import install_web_ui
from verify_draw_archive import archive_art, ROOT, ORIGIN, FixtureSettings

UID = '10990001'
ROLE = {'uid': UID, 'channel': 'official', 'display_name': '演示博士'}
OTHER = dict(ROLE, uid='10990002', display_name='博士二号', channel='bilibili')
TOKEN = 'SYNTHETIC-PASSPORT-NEVER-RETURN'
OFFICIAL_PATH = '/sr/event/gt-aio/gacha-records/'
OFFICIAL_ENTRY = re.compile(
    r'at (?:[^():/]+\()?(https://act\.(?:mihoyo|hoyolab)\.com'
    + re.escape(OFFICIAL_PATH) + r'index\.[a-f0-9]{8,64}\.js):[0-9]+:[0-9]+\)?'
)
SUMMARY = {'uid': '100012345', 'recent': [{'name': name} for name in ['黄泉','花火','银狼','希儿']],
           'pools': [{'label': '角色活动跃迁', 'pity': 26, 'records': [{'name': '黄泉', 'count': 75},
                                                                     {'name': '花火', 'count': 46}]},
                     {'label': '光锥活动跃迁', 'pity': 0, 'records': [{'name': '于夜色中', 'count': 61}]}]}


def history(count):
    return {'uid': UID, 'list': [
        {'poolName': '标准寻访', 'category': 'normal', 'charName': '能天使' if i in (4, 47) else '芬',
         'gachaTs': str(1768000000000+i//10*86400000), 'pos': i % 10, 'rarity': 5 if i in (4, 47) else 2}
        for i in range(count)
    ]}


def anonymous_session_frame(error, script_frames):
    """Attribute only the observed logged-out error to its requesting direct child frame.

    A local exception with the same name or message must still fail the run, even
    if its stack mentions an official script further down. The caller separately
    checks that this exact frame actually displayed the official login view.
    """
    if error.name != 'SessionError' or error.message != 'SessionNotReady':
        return None
    lines = (error.stack or '').splitlines()
    source = OFFICIAL_ENTRY.fullmatch(lines[1].strip()) if len(lines) > 1 else None
    return script_frames.get(source[1]) if source else None


class LocalSummary:
    connected = False

    def status(self):
        return {'available': True, 'busy': False, 'regions': {
            'cn': {'bound': self.connected, 'uid': SUMMARY['uid'] if self.connected else '', 'saved': self.connected},
            'os': {'bound': False, 'uid': '', 'saved': False}}}

    async def handle(self, data):
        assert data['expected_uid'] == (SUMMARY['uid'] if self.connected else '')
        assert data['region'] == 'cn'
        self.connected = data['action'] != 'forget'
        result = self.status()
        if self.connected:
            result.update(region='cn', summary=SUMMARY)
        return result


def verify(args, client, browser, remote):
    page = browser.new_page(viewport={'width': 1440, 'height': 960}, reduced_motion='reduce',
                            locale='zh-CN', service_workers='block')
    page.set_default_timeout(30000)
    expect.set_options(timeout=30000)
    errors, posts = [], []
    script_frames, session_frames, login_frames = {}, [], set()
    _, assets = archive_art()
    def page_error(error):
        source = anonymous_session_frame(error, script_frames) if args.public else None
        if source is not None:
            session_frames.append(source)
        else:
            errors.append(error.name)

    page.on('pageerror', page_error)

    def intercept(route):
        req = route.request
        url = urlsplit(req.url)
        if url.netloc != '127.0.0.1:8010':
            if req.url in assets and req.resource_type == 'image':
                assert 'referer' not in req.headers
                if args.public:
                    return route.continue_()
                return route.abort()
            if req.frame != page.main_frame and url.scheme=='https':
                if args.public:
                    if (req.resource_type == 'script' and req.frame.parent_frame == page.main_frame
                            and url.netloc in ('act.mihoyo.com', 'act.hoyolab.com')
                            and req.frame.url.partition('#')[0] ==
                            f'https://{url.netloc}{OFFICIAL_PATH}index.html?lang=zh-cn'):
                        script_frames[req.url] = req.frame
                    return route.continue_()
                if req.resource_type == 'document':
                    return route.fulfill(content_type='text/html; charset=utf-8', body='<h1>跃迁记录统计</h1>')
            return route.abort()
        if req.method == 'POST':
            assert TOKEN not in (req.post_data or '')
            posts.append(url.path)
        response = client.request(req.method, url.path+('?' + url.query if url.query else ''),
                                  headers=req.headers,content=req.post_data_buffer)
        if url.path.startswith('/api/draw-archive/'):
            assert TOKEN.encode() not in response.content
            assert 'no-store' in response.headers['cache-control']
            if response.status_code >= 400 and response.status_code != 409:
                errors.append((url.path, response.status_code))
        route.fulfill(status=response.status_code,headers=dict(response.headers),body=response.content)

    page.route('**/*', intercept)
    board = page.locator('.draw-book')
    panel = board.locator('.draw-connect')

    def click(label):
        board.get_by_role('button',name=label,exact=True).click()

    def snap(tag,width=1440):
        page.set_viewport_size({'width':width,'height':960 if width>800 else 860})
        page.evaluate('window.scrollTo(0,0)')
        page.wait_for_timeout(400)
        assert page.evaluate('document.documentElement.scrollWidth-innerWidth<=1'),tag
        if panel.locator('iframe').count():
            assert panel.locator('iframe').evaluate("""el=>{
                const rect=el.getBoundingClientRect(), outer=el.parentElement.getBoundingClientRect()
                return el.clientWidth>=499 && Math.abs(rect.width-outer.width)<=1 &&
                    Math.abs(rect.height-outer.height)<=1 && Math.abs(rect.left-outer.left)<=1
            }"""), tag
            if width < 500:
                # A full-page screenshot pins the mobile navigation inside a tall
                # capture. Also inspect the actual viewport with the login centered.
                panel.locator('.dc-screen').evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
                page.wait_for_timeout(400)
                page.screenshot(path=str(args.out/(tag+'-viewport.png')),animations='disabled')
                page.evaluate('window.scrollTo(0,0)')
                page.wait_for_timeout(250)
        if args.public:
            board.locator('.db-cover img').first.evaluate('img=>img.decode()',timeout=30000)
            # Wait for the public portraits, not just the container gradients.
            if panel.locator('.rs-data').count():
                portraits = panel.locator('.rs-data .archive-portrait img')
                expected = len(SUMMARY['recent']) + sum(len(pool['records']) for pool in SUMMARY['pools'])
                expect(portraits).to_have_count(expected)
                for img in portraits.all():
                    img.evaluate('el=>el.decode()', timeout=30000)
        page.screenshot(path=str(args.out/(tag+'.png')),full_page=True,animations='disabled')

    def open_game(name):
        page.goto(ORIGIN+'/#/',wait_until='domcontentloaded')
        page.locator('#workspace-sidebar').get_by_role('link',name=name,exact=True).click()
        expect(board.locator('h1')).to_have_text(name)

    try:
        open_game('明日方舟')
        click('登录授权')
        snap('arknights-connect')
        click('森空岛扫码')
        expect(panel.locator('img[alt*=二维码]')).to_be_visible()
        expect(panel.locator('.dc-role')).to_have_count(2)
        snap('arknights-roles',390)
        panel.locator('.dc-role').first.click()
        total=board.locator('.db-head-stats strong').first
        expect(total).to_have_text('50')
        expect(board.locator('.db-message')).to_contain_text('已新增 50')
        assert posts.count('/api/draw-archive/arknights/import')==1
        assert TOKEN not in page.content()
        page.reload(wait_until='domcontentloaded')
        expect(total).to_have_text('50')
        click('刷新寻访记录')
        expect(board.locator('.db-message')).to_contain_text('已是最新')
        assert posts.count('/api/draw-archive/arknights/import')==1
        remote.return_value=history(60)
        click('刷新寻访记录')
        expect(total).to_have_text('60')
        expect(board.locator('.db-message')).to_contain_text('已新增 10')
        assert posts.count('/api/draw-archive/arknights/import')==2
        snap('arknights-refreshed')
        snap('arknights-refreshed-phone',320)
        conflicting=history(70)
        conflicting['list'][4]['charName']='银灰'
        remote.return_value=conflicting
        click('刷新寻访记录')
        expect(board.locator('.db-message')).to_contain_text('核对')
        expect(total).to_have_text('60')
        assert posts.count('/api/draw-archive/arknights/import')==2
        page.reload(wait_until='domcontentloaded')
        remote.side_effect=ArknightsSyncError('鹰角登录已失效，请重新授权明日方舟',expired=True)
        click('刷新寻访记录')
        expect(board.get_by_role('alert')).to_contain_text('已失效')
        expect(total).to_have_text('60')
        expect(panel.get_by_role('button',name='登录授权')).to_be_visible()
        print('Arknights: consent, two roles, first merge, restart, duplicate, +10, conflict and expired grant passed',flush=True)

        page.set_viewport_size({'width':1440,'height':960})
        open_game('崩坏：星穹铁道')
        expect(panel.locator('iframe')).to_have_count(0)
        click('打开官方统计')
        for region, host in [('cn','act.mihoyo.com'),('os','act.hoyolab.com')]:
            if region=='os':
                panel.get_by_label('官方跃迁统计区服').select_option('os')
            frame=panel.locator('iframe')
            expect(frame).to_have_attribute('referrerpolicy','no-referrer')
            assert frame.get_attribute('src')==f'https://{host}{OFFICIAL_PATH}index.html?lang=zh-cn'
            expect(frame.content_frame.locator('body')).to_contain_text('跃迁记录统计')
            if args.public:
                expect(frame.content_frame.locator('iframe').first).to_be_visible()
                login=frame.content_frame.locator('iframe').first.content_frame
                expect(login.locator('body')).to_contain_text('登录')
                login_frames.add(frame.element_handle().content_frame())
            previous=frame.element_handle()
            click('刷新跃迁统计')
            previous.wait_for_element_state('hidden')
            expect(frame.content_frame.locator('body')).to_contain_text('跃迁记录统计')
            if args.public:
                login_frame = frame.content_frame.locator('iframe').first
                expect(login_frame).to_be_visible()
                expect(login_frame.content_frame.locator('body')).to_contain_text('登录')
                login_frames.add(frame.element_handle().content_frame())
            snap('star_rail-official-'+region)
            if region=='cn':
                snap('star_rail-official-phone',390)
                snap('star_rail-official-narrow',320)
        click('收起')
        panel.get_by_label('官方跃迁统计区服').select_option('cn')
        click('本机连接')
        click('打开官方登录窗口')
        expect(panel.locator('.rs-pool')).to_have_count(2)
        expect(panel.locator('.rs-count strong').last).to_have_text('0')
        snap('star_rail-local-summary')
        snap('star_rail-local-phone',390)
        page.reload(wait_until='domcontentloaded')
        click('刷新五星和垫抽')
        expect(panel.locator('.rs-count strong').first).to_have_text('26')
        click('清除本机连接')
        click('确认清除')
        expect(board.locator('.db-message')).to_contain_text('已清除')
        assert '/api/draw-archive/star_rail/import' not in posts
        if session_frames:
            assert all(frame in login_frames for frame in session_frames), 'Unverified SessionNotReady frame'
            print(f'Official signed-out iframe events confirmed with login UI: {len(session_frames)}', flush=True)
        assert not errors,errors
        print('Rail: embedded CN & global, reload, switch, isolated native summary, restart, forget passed', flush=True)
    except Exception:
        print('Last UI state:',board.inner_text(timeout=4000)[:600],errors[:3])
        page.screenshot(path=str(args.out/'failure.png'),full_page=True)
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public',action='store_true')
    parser.add_argument('--browser')
    parser.add_argument('--dist',type=Path,default=ROOT/'frontend'/'dist',
                        help='Local SPA build containing index.html')
    parser.add_argument('--out',type=Path,default=ROOT/'data'/'archive-connected')
    args=parser.parse_args()
    args.dist=args.dist.resolve()
    if not (args.dist/'index.html').is_file():
        parser.error('--dist must contain a built local index.html')
    args.out.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory() as temp, patch('game_assistant.star_rail_portal.Portal',return_value=LocalSummary()), \
            patch('game_assistant.web_ui.install_web_ui', partial(install_web_ui, dist_dir=args.dist)):
        app=create_app(settings=FixtureSettings(db_path=str(Path(temp)/'fixture.db'),bilibili_sources={}),start_scheduler=False)
        passport=app.state.archive_passport
        passport.provider.scan_start=AsyncMock(return_value=('synthetic-scan-id','hypergryph://scan_login?demo=not-a-real-code'))
        passport.provider.scan_state=AsyncMock(return_value=('confirmed','synthetic-confirmation'))
        passport.provider.scan_token=AsyncMock(return_value=TOKEN)
        with patch('game_assistant.archive_passport.arknights_history',return_value=history(50)) as remote, \
             patch('game_assistant.archive_passport.arknights_roles',return_value=[ROLE,OTHER]), \
             closing(app.state.store._conn), TestClient(app,base_url=ORIGIN,client=('127.0.0.1',42424)) as client, \
             sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=args.browser,headless=True)
            try:
                verify(args,client,browser,remote)
            finally:
                browser.close()


if __name__=='__main__':
    main()
