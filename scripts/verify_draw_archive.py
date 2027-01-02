"""Replay the Windows SPA against an isolated FastAPI client. No game connections.

Build frontend first. Requires the qq-render extra and a Playwright Chromium, or
pass --browser with a local Chromium executable. All inputs are synthetic.
"""
import argparse
import json
import re
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright, expect

from game_assistant.api import create_app
from game_assistant.config import Settings

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'http://127.0.0.1:8010'


def archive_art():
    scenes = json.loads((ROOT / 'src/game_assistant/web_art.json').read_bytes())['scenes']
    covers, images = {}, set()
    for game, key in [('arknights', 'ark'), ('star_rail', 'rail')]:
        catalog = json.loads((ROOT / 'frontend/src' / f'archive-{key}-art.json').read_bytes())
        covers[game] = scenes[game]['url']
        images.update([covers[game], scenes['face-' + game]['url'], *catalog['avatars'].values()])
    return covers, images


class FixtureSettings(Settings):
    @classmethod
    def settings_customise_sources(cls, settings_cls, init_settings, **kwargs):
        return (init_settings,)


def paste_synthetic_history(textarea):
    # Use a synthetic clipboard event, never read or replace the system clipboard.
    textarea.evaluate("""async el => {
      const c=document.createElement('canvas')
      c.width=1440; c.height=440
      const x=c.getContext('2d')
      x.fillStyle='white'; x.fillRect(0,0,c.width,c.height)
      x.fillStyle='black'; x.font='32px "Microsoft YaHei"'
      ;[['角色','三月七(4星)','角色活动跃迁','2026-01-02 08:02:00'],
        ['角色','银狼(5星)','角色活动跃迁','2026-01-02 08:01:00'],
        ['光锥','唯有沉默(4星)','角色活动跃迁','2026-01-02 08:00:00']]
        .forEach((r,i)=>r.forEach((t,j)=>x.fillText(t,[70,285,615,965][j],110+i*110)))
      const png=await new Promise(resolve=>c.toBlob(resolve,'image/png'))
      const dt=new DataTransfer()
      dt.items.add(new File([png],'history.png',{type:'image/png'}))
      el.dispatchEvent(new ClipboardEvent('paste',{bubbles:true,cancelable:true,clipboardData:dt}))
    }""")


def verify_arknights_helper(page, client, board, click):
    """Run the served user script against a local fixture, including a split ten-pull."""
    helper=client.get('/arknights-history.user.js')
    assert helper.status_code == 200 and helper.text.startswith('// ==UserScript==')
    url='https://ak.hypergryph.com/user/headhunting'
    site=page.context.new_page()
    # This page has no third-party scripts, network access, or real user data.
    fixture="""<!doctype html><meta charset="utf-8"><div class="Q0fxVJ">
      <div class="XcmqFz"><div class="sgiXi_ u1Ype_">标准寻访</div><div class="sgiXi_">中坚寻访</div></div>
      <div class="SFeV9V"><div class="LrwtC8">寻访卡池获得干员获得时间</div>
        <div class="ejX_jI"></div><div class="UEeNdi"><div class="W3e0Xf">1</div><div class="sgiXi_">下一页</div></div>
      </div></div><script>
      const tabs=document.querySelectorAll('.XcmqFz .sgiXi_'), next=document.querySelector('.UEeNdi .sgiXi_')
      function render(category,page){
        const classic=category===1
        const items=classic ? ['桃金娘'] : page===1 ? ['白面鸮',...Array(5).fill('芬')] : ['芬','芬','芬','能天使']
        tabs.forEach((el,i)=>el.classList.toggle('u1Ype_',i===category))
        document.querySelector('.W3e0Xf').textContent=page
        next.classList.toggle('PT8lcr',classic||page===2)
        const colors={'桃金娘':'gfxsBX','能天使':'Mq8_OO','白面鸮':'ejfu82'}
        document.querySelector('.ejX_jI').innerHTML=items.map(name=>
          '<div class="gy1mID '+(colors[name]||'')+'"><span class="MDlr04">'+(classic?'中坚寻访':'标准寻访')+
          '</span><span class="VxsT4w"'+(colors[name]?'':' style="color:rgb(166,166,166)"')+'>'+name+'</span><span class="i5wQe6">2026/01/02 04:00:0'+category+
          '</span></div>').join('')
      }
      next.onclick=()=>render(0,2)
      tabs.forEach((tab,i)=>tab.onclick=()=>render(i,1))
      render(0,1)</script>"""
    site.route('**/*', lambda route: route.fulfill(content_type='text/html',body=fixture)
               if route.request.url==url else route.abort())
    try:
        site.set_viewport_size({'width':1200,'height':800})
        site.goto(url)
        site.add_script_tag(content=helper.text)
        with site.expect_download(timeout=12000) as download:
            site.get_by_role('button',name='导出所有分类').click()
        payload=download.value.path().read_bytes()
        rows=json.loads(payload)['records']
        assert len(rows)==11 and [r['pos'] for r in rows[:10]]==list(range(10))
        assert [r['rank'] for r in rows]==[6]+[3]*8+[5,4]
    finally:
        site.close()
    click('导入与备份')
    click('记录文件')
    board.locator('input[accept*="json"]').set_input_files(
        {'name':'arknights-history.json','mimeType':'application/json','buffer':payload})
    uid=board.get_by_placeholder('填写官网所选角色的 UID')
    expect(uid).to_have_value('')
    uid.fill('10000009')
    click('预览记录')
    expect(board.locator('.preview')).to_contain_text('新增 11')
    click('确认导入 11 抽')
    expect(board.locator('.db-head-stats strong').first).to_have_text('11')
    expect(board.locator('.metrics dd').first).to_have_text('9')
    expect(board.locator('.pools button')).to_have_count(2)
    click('导入与备份')
    click('删除当前档案')
    click('确认删除')
    expect(board.get_by_text('已删除这个 UID 的记录和规划',exact=False)).to_be_visible()
    print('Served Arknights helper, two categories, split ten-pull, UID selection and import OK',flush=True)


def linked_file_cycle(page, board, click, snap, count):
    """Emulate selecting an export file with an isolated browser file handle."""
    doc=json.loads((ROOT/'examples'/'draw-archive'/'star_rail.json').read_text('utf-8'))
    doc['hkrpg']=doc['hkrpg'][:1]
    def save_export():
        page.evaluate("""async data => {
          const root=await navigator.storage.getDirectory()
          const f=await root.getFileHandle('synthetic-warp-export.json',{create:true})
          const writer=await f.createWritable()
          await writer.write(JSON.stringify(data))
          await writer.close()
        }""",doc)
    save_export()
    click('记录文件')
    click('关联逐抽文件并预览')
    expect(board.locator('.preview')).to_contain_text('无需重复导入')
    expect(board.get_by_text('解除关联',exact=True)).to_be_enabled()
    doc['hkrpg'][0]['list'].append(dict(doc['hkrpg'][0]['list'][1],
                                        id='9007199254740993008',time='2026-06-21 13:21:00'))
    save_export()
    page.reload()
    expect(board.locator('.db-head-stats strong').first).to_have_text(str(count))
    # The sidebar route restores the last section, including the import page.
    expect(board.get_by_role('button',name='从关联文件更新预览',exact=True)).to_be_enabled()
    click('抽卡统计')
    click('从关联文件更新')
    expect(board.locator('.preview')).to_contain_text('新增 1')
    expect(board.locator('.preview')).to_contain_text('重复 6')
    expect(board.locator('.preview')).to_contain_text('2026-06-21 13:21:00')
    snap('star_rail-linked',1366)
    new_rows=doc['hkrpg'][0]['list']
    new_rows.extend([dict(new_rows[0],id='9007199254740993009',time='2026-06-22 09:00:00'),
                     dict(new_rows[0],id='9007199254740993009',time='2026-06-22 10:00:00')])
    save_export()
    click('从关联文件更新预览')
    expect(board.locator('.preview')).to_contain_text('冲突 2')
    click('跳过同秒 2 抽并重新预览')
    expect(board.locator('.preview')).to_contain_text('冲突 0')
    expect(board.locator('.preview')).to_contain_text('新增 1')
    expect(board.locator('.preview')).not_to_contain_text('2026-06-22')
    click('确认导入 1 抽')
    expect(board.locator('.db-head-stats strong').first).to_have_text(str(count+1))
    click('导入与备份')
    click('解除关联')
    expect(board.get_by_text('解除关联',exact=True)).to_have_count(0)
    print('Linked file persists, update requires a new preview, unlink leaves profile intact OK',flush=True)


def verify(page, client, out, ocr, linked, official_images=False):
    errors, posts = [], []
    page.on('pageerror', lambda err: errors.append(str(err)))
    page.set_default_timeout(12000)
    expect.set_options(timeout=12000)

    _, images = archive_art()

    def intercept(route):
        request = route.request
        parsed = urlsplit(request.url)
        if parsed.netloc != '127.0.0.1:8010':
            if official_images and request.url in images and request.resource_type == 'image':
                assert 'referer' not in request.headers, (urlsplit(request.url).hostname, request.headers['referer'])
                return route.continue_()
            return route.abort()
        if request.method=='POST':
            posts.append(parsed.path)
        target = parsed.path + ('?' + parsed.query if parsed.query else '')
        response = client.request(request.method, target, headers=request.headers, content=request.post_data_buffer)
        if response.status_code >= 400 and parsed.path.startswith('/api/'):
            errors.append((target, response.status_code))
        route.fulfill(status=response.status_code, headers=dict(response.headers), body=response.content)

    page.route('**/*', intercept)
    page.add_init_script("localStorage.setItem('gm-theme','light')")
    if linked:
        page.add_init_script("""window.showOpenFilePicker=async()=>{
            const root=await navigator.storage.getDirectory()
            return [await root.getFileHandle('synthetic-warp-export.json')]
        }""")
    board = page.locator('.draw-book')

    def click(name):
        board.get_by_role('button', name=name, exact=True).click()

    def snap(name, width=1440, theme='light'):
        page.set_viewport_size({'width': width, 'height': 950 if width > 800 else 844})
        page.evaluate('(t)=>{document.documentElement.dataset.theme=t; window.scrollTo(0,0)}',theme)
        page.evaluate('document.fonts.ready')
        if official_images:
            page.wait_for_function('document.querySelector(".db-cover img")?.naturalWidth > 0', timeout=30000)
        else:
            expect(board.locator('.db-cover')).to_be_visible()
        page.wait_for_timeout(300)
        overflow = page.evaluate('document.documentElement.scrollWidth-innerWidth')
        assert overflow <= 1, (name, width, overflow)
        if width>960:
            hit = page.evaluate("""() => {
              const menu = document.querySelector('.floating-navigation').getBoundingClientRect()
              return [...document.querySelectorAll('.draw-book > *')].filter(el => {
                const r = el.getBoundingClientRect()
                return r.width && r.top < menu.bottom-1 && r.bottom > menu.top+1 &&
                  r.left < menu.right-1 && r.right > menu.left+1
              }).map(el => el.className)
            }""")
            assert not hit, (name, 'covered by navigation', hit)
        page.screenshot(path=str(out/(name+'.png')),animations='disabled',full_page=width>960)
        print(name,'OK',flush=True)

    for game in ['arknights','star_rail']:
        ak = game == 'arknights'
        count = 10 if ak else 6
        uid = '10000001' if ak else '100000002'
        page.goto(ORIGIN+'/#/')
        title='明日方舟' if ak else '崩坏：星穹铁道'
        page.set_viewport_size({'width':1440,'height':950})
        page.locator('#workspace-sidebar').get_by_role('link',name=title,exact=True).click()
        expect(board.locator('h1')).to_have_text(title)
        expect(board.get_by_text('查看演示')).to_be_enabled()
        snap(game+'-empty')
        click('查看演示')
        expect(board.locator('.db-head-stats')).to_contain_text('549')
        snap(game+'-desktop',1440,'light' if ak else 'dark')
        grip=page.locator('.navigation-grip')
        grip.press('ArrowRight')
        expect(page.locator('.workbench')).to_have_attribute('data-nav-side','right')
        snap(game+'-right',1170)
        grip.press('ArrowLeft')
        expect(page.locator('.workbench')).to_have_attribute('data-nav-side','left')
        board.locator('.db-cover').click()
        snap(game+'-mobile',390,'dark' if ak else 'light')
        snap(game+'-narrow',320)
        board.locator('.pools button').nth(1).click()
        expect(board.locator('.metrics')).to_contain_text('25')
        click('逐抽明细')
        click('下一页')
        expect(board.locator('.pages')).to_contain_text('2 /')
        board.get_by_role('searchbox').fill('银灰' if ak else '希儿')
        expect(board.locator('ol li')).to_have_count(1)
        snap(game+'-records',390)
        click('攒抽规划')
        snap(game+'-plan',1280)
        click('退出演示')
        click('导入与备份')
        snap(game+'-import',1366)
        snap(game+'-import-phone',360,'dark')
        board.locator('input[accept*="json"]').set_input_files(ROOT/'examples'/'draw-archive'/(game+'.json'))
        if not ak:
            board.get_by_role('combobox',name='文件内 UID').click()
            board.get_by_role('option',name=uid).click()
            click('预览记录')
        expect(board.locator('.preview')).to_contain_text('新增 '+str(count))
        snap(game+'-preview',1280)
        click('确认导入 '+str(count)+' 抽')
        expect(board.locator('.db-head-stats strong').first).to_have_text(str(count))
        expect(board.locator('.metrics dd').first).to_have_text('4' if ak else '1')
        click('攒抽规划')
        board.get_by_placeholder('下一期活动').fill('测试计划')
        board.locator('input[type=number]').nth(1).fill('24000')
        if not ak:
            board.get_by_label('星轨通票', exact=True).fill('28')
            expect(board.locator('dl')).to_contain_text('28 张')
            expect(board.locator('dl')).to_contain_text('150 抽')
        click('保存规划')
        expect(board.get_by_text('规划已保存')).to_be_visible()
        page.reload()
        expect(board.locator('.db-head-stats strong').first).to_have_text(str(count))
        click('攒抽规划')
        expect(board.get_by_placeholder('下一期活动')).to_have_value('测试计划')
        if not ak:
            expect(board.get_by_label('星轨通票', exact=True)).to_have_value('28')
        click('导入与备份')
        if not ak:
            with page.expect_download() as uigf:
                click('导出 UIGF')
            assert len(json.loads(uigf.value.path().read_text('utf-8'))['hkrpg'][0]['list']) == count
        with page.expect_download() as saved:
            click('导出备份')
        data = saved.value.path().read_bytes()
        assert json.loads(data)['plan']['currency'] == 24000
        board.locator('input[accept*="json"]').set_input_files({'name':'backup.json','mimeType':'application/json','buffer':data})
        expect(board.locator('.preview')).to_contain_text('无需重复导入')
        click('取消预览')
        click('截图或补录')
        textarea=board.locator('textarea')
        if not ak and ocr:
            before=len(posts)
            paste_synthetic_history(textarea)
            expect(textarea).to_have_value(re.compile('2026-01-02'),timeout=60000)
            assert len(textarea.input_value().splitlines())==3
            assert len(posts)==before, 'OCR should not submit images or drafts'
            snap(game+'-paste',1280)
            print('Synthetic screenshot via paste, recognition without upload OK', flush=True)
        overlap=json.loads(data)['records'][0]['time']
        textarea.fill(overlap+' 4 '+('砾' if ak else '三月七')+'\n2026-06-20 12:00:00 4 '+('桃金娘' if ak else '丹恒'))
        board.locator('input[placeholder="填写游戏 UID"]').fill(uid)
        click('预览补录')
        expect(board.locator('.preview')).to_contain_text('冲突 1')
        draft=textarea.input_value()
        click('取消预览')
        expect(textarea).to_have_value(draft)
        click('预览补录')
        click('跳过同秒 1 抽并重新预览')
        expect(board.locator('.preview')).to_contain_text('冲突 0')
        click('确认导入 1 抽')
        expect(board.locator('.db-head-stats strong').first).to_have_text(str(count+1))
        click('导入与备份')
        if not ak and linked:
            linked_file_cycle(page,board,click,snap,count+1)
        click('删除当前档案')
        click('确认删除')
        expect(board.get_by_text('已删除这个 UID 的记录和规划',exact=False)).to_be_visible()
        click('抽卡统计')
        expect(board.get_by_text('查看演示')).to_be_visible()
        if ak:
            verify_arknights_helper(page, client, board, click)
        print(game, 'import, save, refresh, export, duplicate, manual, delete OK',flush=True)
    assert not errors, errors


def verify_portable(page, path, out):
    """Replay the single HTML file with networking blocked."""
    errors, requests = [], []
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('console',lambda e: errors.append(e.text[:240]) if e.type=='error' else None)
    page.on('request',lambda req: requests.append(req.url[:180]) if not req.url.startswith(('file:','data:')) else None)
    page.context.set_offline(True)
    page.goto(path.resolve().as_uri())
    assert not errors,errors
    page.set_viewport_size({'width':1320,'height':930})
    board=page.locator('.draw-book')
    expect(board.locator('.db-cover')).to_be_visible()
    expect(board.locator('.db-cover img, .archive-portrait img')).to_have_count(0)
    def click(title):
        page.get_by_role('button',name=title,exact=True).click()
    def screen(tag):
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        page.screenshot(path=str(out/(tag+'.png')),animations='disabled',full_page=True)
    expect(board.locator('h1')).to_have_text('明日方舟')
    expect(board.locator('.db-head-stats')).to_contain_text('549')
    screen('preview-arknights')
    click('星穹铁道')
    click('切换明暗主题')
    expect(board.locator('h1')).to_have_text('崩坏：星穹铁道')
    board.locator('.pools button').nth(1).click()
    expect(board.locator('.metrics dd').first).to_have_text('25')
    click('逐抽明细')
    board.get_by_role('searchbox').fill('希儿')
    expect(board.locator('ol li')).to_have_count(1)
    click('攒抽规划')
    board.locator('input[type=number]').nth(1).fill('24000')
    expect(board.locator('dl')).to_contain_text('162')
    click('导入与备份')
    expect(board).to_contain_text('UIGF')
    expect(board.locator('input')).to_have_count(0)
    click('抽卡统计')
    page.set_viewport_size({'width':360,'height':800})
    screen('preview-rail-mobile')
    page.set_viewport_size({'width':320,'height':760})
    screen('preview-rail-narrow')
    picker=page.get_by_label('离线试读文件')
    picker.set_input_files(ROOT/'examples'/'draw-archive'/'star_rail.json')
    choose=page.get_by_role('combobox',name='游戏 UID')
    expect(choose).to_be_visible()
    expect(page.get_by_role('button',name='查看统计')).to_be_disabled()
    choose.select_option('100000002')
    screen('preview-rail-select')
    click('查看统计')
    expect(board.locator('.db-head-stats strong').first).to_have_text('6')
    expect(board.locator('.metrics dd').first).to_have_text('1')
    expect(board).to_contain_text('试读 · UID 100000002')
    screen('preview-rail-file')
    picker.set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'{'})
    expect(page.get_by_role('alert')).to_contain_text('JSON')
    click('关闭')
    expect(board.locator('.db-head-stats strong').first).to_have_text('6')
    click('明日方舟')
    page.set_viewport_size({'width':1320,'height':930})
    picker.set_input_files(ROOT/'examples'/'draw-archive'/'arknights.json')
    click('查看统计')
    expect(board.locator('.db-head-stats strong').first).to_have_text('10')
    expect(board.locator('.metrics dd').first).to_have_text('4')
    screen('preview-arknights-file')
    click('清除并返回演示')
    expect(board.locator('.db-head-stats strong').first).to_have_text('549')
    expect(page.locator('body')).not_to_contain_text('10000001')
    click('星穹铁道')
    expect(board.locator('.db-head-stats strong').first).to_have_text('6')
    click('清除并返回演示')
    page.reload()
    expect(board.locator('.db-head-stats strong').first).to_have_text('549')
    assert not page.evaluate('Object.values(localStorage).some(s=>s.includes("100000002"))')
    assert not errors,errors
    assert not requests,requests
    print('Offline file, both dashboards, JSON trials, UID selection, clear, charts, filters, budget, theme, zero network OK')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser')
    parser.add_argument('--official-images',action='store_true',help='Allow only publisher images in the static catalogs')
    parser.add_argument('--ocr',action='store_true',help='Also replay a synthetic Simplified Chinese screenshot on Windows')
    parser.add_argument('--linked',action='store_true',help='Exercise IndexedDB association with an origin-private test file')
    parser.add_argument('--preview-only',type=Path,help='Verify a self-contained archive HTML file instead of the server')
    parser.add_argument('--out', type=Path, default=ROOT/'data'/'archive-qa')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    if args.preview_only:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=args.browser,headless=True)
            try:
                verify_portable(browser.new_page(reduced_motion='reduce',locale='zh-CN',color_scheme='light'),
                                args.preview_only,args.out)
            finally:
                browser.close()
        return
    assert (ROOT/'frontend'/'dist'/'index.html').exists(), 'Build the local frontend first'
    with TemporaryDirectory() as temp, sync_playwright() as pw:
        app = create_app(settings=FixtureSettings(db_path=str(Path(temp)/'fixture.db'),bilibili_sources={}), start_scheduler=False)
        with closing(app.state.store._conn), TestClient(app,base_url=ORIGIN,client=('127.0.0.1', 41991)) as client:
            browser = pw.chromium.launch(executable_path=args.browser,headless=True,
                                         args=['--log-file='+str(args.out.resolve()/'chromium.log')])
            context = browser.new_context(reduced_motion='reduce', locale='zh-CN',service_workers='block')
            page = context.new_page()
            try:
                verify(page,client,args.out,args.ocr,args.linked,args.official_images)
            except Exception:
                print(page.locator('body').inner_text()[:1200])
                page.screenshot(path=str(args.out/'failure.png'),full_page=True)
                raise
            finally:
                browser.close()


if __name__ == '__main__':
    main()
