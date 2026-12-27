"""The built picture page in an isolated Chromium context; no network/profile.

Browser and font installation are deployment prerequisites, never runtime downloads.
"""
import asyncio
from collections import OrderedDict
import hashlib
import json
import os
import re
from pathlib import Path
import sys
import time

from .assets import mode_options
from .rendering import SummaryRenderer, RenderingUnavailable, RENDER_TIMING
from .a_rendering import AImageRenderer, SHEET_PAGE

KINDS = frozenset(('calendar','guide','overview','help','summary','news','account','tip','role','roster','pulls','plan','trial',
    'lands','combat','income','areas','achievements','houses','cars','teams','regions','challenges','ship','medals'))
MIB = 1024 * 1024
# A long-lived browser is replaced between renders before the service reaches
# its memory ceiling (both 2026-11 and 2026-12 outages followed days of uptime).
RECYCLE_AGE_SECONDS = 24 * 3600
RECYCLE_MEMORY_RATIO = .85
RECYCLE_MEMORY_MIN_AGE_SECONDS = 3600


def _cgroup_dir():
    """This process's cgroup v2 directory, or None outside Linux cgroup v2."""
    try:
        for line in Path('/proc/self/cgroup').read_text().splitlines():
            if line.startswith('0::'):
                path = Path('/sys/fs/cgroup') / line[3:].strip().lstrip('/')
                return path if path.is_dir() else None
    except OSError:
        pass
    return None


def _cgroup_value(directory, name, key=None):
    """One integer from a cgroup file (or one key of memory.stat); 'max' and errors are None."""
    try:
        text = (directory / name).read_text()
    except OSError:
        return None
    if key is not None:
        text = next((line.split()[1] for line in text.splitlines() if line.split()[:1] == [key]), '')
    text = text.strip()
    return int(text) if text.isdigit() else None


def validate_snapshot(value):
    keys = {'schema_version','kind','game','display_data','as_of','page','title','next_command','theme'}
    if not isinstance(value, dict) or set(value) != keys or value['schema_version'] != 1 or value['kind'] not in KINDS:
        raise RenderingUnavailable('qq_browser_invalid_snapshot')
    if value['game'] not in ('all','wuthering_waves','nte','endfield') or value['theme'] not in ('light','dark'):
        raise RenderingUnavailable('qq_browser_invalid_snapshot')
    if type(value['page']) is not int or not 1 <= value['page'] <= 100:
        raise RenderingUnavailable('qq_browser_invalid_snapshot')
    for key, limit in (('as_of',64),('title',128),('next_command',128)):
        if not isinstance(value[key], str) or not 1 <= len(value[key]) <= limit or not value[key].isprintable():
            raise RenderingUnavailable('qq_browser_invalid_snapshot')
    from datetime import datetime
    try: datetime.fromisoformat(value['as_of'])
    except ValueError: raise RenderingUnavailable('qq_browser_invalid_snapshot') from None
    if not isinstance(value['display_data'], dict): raise RenderingUnavailable('qq_browser_invalid_snapshot')
    from . import draw_sheet, report_sheet
    # The module that lists the fields of a kind and cleans them.
    shaped = {kind:module for module in (draw_sheet,report_sheet) for kind in module.SHAPES}
    expected = {'calendar':{'games','snapshots'},'guide':{'guide'},**dict.fromkeys(('overview','summary'),{'cards','missing','games','snapshots'}),'news':{'sources','articles','limit'},'account':{'grants','reason','steps','footer'},
        'tip':{'title','reason','look','steps','lines','also','rows','footer','portrait_url','qr'},'help':{'sections','portrait_url'},
        'role':{'entry','detail','source','observed','form','art','guide','fallback_url'},'roster':{'entries','source','command'},**{kind:set(module.SHAPES[kind]) for kind,module in shaped.items()}}
    if value['kind'] == 'role' and 'role_progress' in value['display_data']:
        expected['role'].add('role_progress')
    if set(value['display_data']) != expected[value['kind']]: raise RenderingUnavailable('qq_browser_invalid_snapshot')
    count = 0
    from .render_snapshot import CALENDAR, VERSION
    def strings(values):
        if not isinstance(values,list) or any(not isinstance(item,str) for item in values):raise RenderingUnavailable('qq_browser_invalid_snapshot')
    if value['kind'] in ('overview','summary','news','account','tip','role','roster',*shaped):
        # These are built field by field; anything else in them did not come from there.
        from . import account_view, news, role_sheet, tips
        from .overview import clean_card, clean_missing
        data=value['display_data']
        try:
            if value['kind'] in shaped:known=value['game']!='all' and shaped[value['kind']].clean(value['kind'],data)==data
            elif value['kind'] in ('role','roster'):known=value['game']!='all' and (role_sheet.clean if value['kind']=='role' else role_sheet.clean_roster)(data)==data
            elif value['kind'] in ('news','account','tip'):known={'news':news,'account':account_view,'tip':tips}[value['kind']].clean(data)==data
            else:known=len(data['cards'])<=(3 if value['kind']=='overview' else 1) and [clean_card(card) for card in data['cards']]==data['cards'] and clean_missing(data['missing'])==data['missing']
        except (KeyError,TypeError,AttributeError,ValueError):raise RenderingUnavailable('qq_browser_invalid_snapshot') from None
        if not known:raise RenderingUnavailable('qq_browser_private_field')
    guide_fields=frozenset('guide id name game title sections key text note sourceId author version url aliases attribute element role status image sources asset_hints freshness mark lines review suggestion blocks parts notices credit facts command art also listed missing'.split()) if value['kind']=='guide' else frozenset()
    if value['kind']=='guide' and not isinstance(value['display_data']['guide'],dict):raise RenderingUnavailable('qq_browser_invalid_snapshot')
    if value['kind']=='guide':
        for field in ('review', 'suggestion'):
            line = value['display_data']['guide'].get(field, '')
            if not isinstance(line, str) or len(line) > 170:
                raise RenderingUnavailable('qq_browser_invalid_snapshot')
    if value['kind']=='guide' and 'freshness' in value['display_data']['guide']:
        # Short presentation text only: an optional mark and at most four lines.
        freshness=value['display_data']['guide']['freshness']
        if not isinstance(freshness,dict) or set(freshness)!={'mark','lines'} or freshness['mark'] is not None and (not isinstance(freshness['mark'],str) or len(freshness['mark'])>32):raise RenderingUnavailable('qq_browser_invalid_snapshot')
        strings(freshness['lines'])
        if len(freshness['lines'])>4 or any(len(line)>120 for line in freshness['lines']):raise RenderingUnavailable('qq_browser_data_limit')
    from . import account_view, news, overview, role_sheet, tips
    own_fields={'role':role_sheet,'roster':role_sheet,'overview':overview,'summary':overview,'news':news,'account':account_view,'tip':tips,**shaped}.get(value['kind'])
    sheet_fields=own_fields.FIELDS if own_fields else frozenset(('sections','title','syntax','text','lines','portrait_url')) if value['kind']=='help' else frozenset()
    display_keys=sheet_fields|CALENDAR|VERSION|guide_fields|frozenset('games snapshots game_id display_name events payload fetched_at state complete stale wuthering_waves nte endfield'.split())
    def inspect(node, depth=0):
        nonlocal count
        count += 1
        if count > 30000 or depth > 16: raise RenderingUnavailable('qq_browser_data_limit')
        if isinstance(node, dict):
            if len(node)>128: raise RenderingUnavailable('qq_browser_data_limit')
            for key, child in node.items():
                if not isinstance(key,str) or key not in display_keys or len(key)>96 or any(word in key.lower() for word in ('token','password','cookie','credential','openid','account_id','user_id','authorization','uid')) and key!='guide':
                    raise RenderingUnavailable('qq_browser_private_field')
                inspect(child,depth+1)
        elif isinstance(node,list):
            if len(node)>2000: raise RenderingUnavailable('qq_browser_data_limit')
            for child in node:inspect(child,depth+1)
        elif isinstance(node,str):
            if len(node)>8000 or '\x00' in node: raise RenderingUnavailable('qq_browser_data_limit')
        elif node is not None and type(node) not in (bool,int,float):raise RenderingUnavailable('qq_browser_invalid_snapshot')
    inspect(value['display_data'])
    try:encoded=json.dumps(value,ensure_ascii=False,allow_nan=False)
    except (TypeError,ValueError):raise RenderingUnavailable('qq_browser_invalid_snapshot') from None
    if len(encoded.encode())>1024*1024:raise RenderingUnavailable('qq_browser_data_limit')
    return json.loads(encoded)


class BrowserRenderer(AImageRenderer,SummaryRenderer):
    def __init__(self, *, dist_path='', executable_path='', enabled=True, art_directory='', **kwargs):
        super().__init__(**kwargs)
        self.enabled = enabled
        self.dist = Path(dist_path).resolve() if dist_path else Path(__file__).resolve().parents[3] / 'frontend' / 'dist'
        self.executable_path=executable_path
        self._playwright=None
        self._browser=None
        self.last_state=None
        self.cleanup_seconds=2
        self.disabled_reason=None
        self._memo={}
        self._a_context=self._a_page=self._a_session=None
        self._a_build=None;self._a_images={};self._a_forbidden=[]
        self._opening=None
        self._a_asset_misses=[]
        # Scenes already reduced for an event, by file name: every calendar repeats most of them.
        self._event_art=OrderedDict()
        # How long a clean-up waits for a browser that is still starting before it stops it.
        self.opening_seconds=10
        self.art=None
        if art_directory:
            from game_assistant.web_art import WebArt
            self.art=WebArt(art_directory)
        self._launched_at=None

    async def _bounded_close(self, operation):
        task=asyncio.create_task(operation)
        done,_=await asyncio.wait({task},timeout=self.cleanup_seconds)
        if done:
            result=await asyncio.gather(task,return_exceptions=True)
            return not isinstance(result[0],BaseException)
        task.cancel()
        task.add_done_callback(lambda value: value.exception() if not value.cancelled() else None)
        return False

    async def _recycle(self):
        # Own Playwright driver process only. Killing its browser descendants is
        # a final bounded fault cleanup, never a user's installed browser/profile.
        opening=self._opening
        if opening is not None and not opening.done() and opening is not asyncio.current_task():
            await asyncio.wait({opening},timeout=self.opening_seconds)
            if not opening.done():
                opening.cancel();await asyncio.wait({opening},timeout=self.cleanup_seconds)
        runtime,browser=self._playwright,self._browser
        self._playwright=self._browser=None;self._launched_at=None
        self._a_context=self._a_page=self._a_session=None
        self._a_build=None;self._a_images={}
        browser_closed=browser is None or await self._bounded_close(browser.close())
        runtime_closed=runtime is None or await self._bounded_close(runtime.stop())
        if browser_closed and runtime_closed:return
        process=getattr(getattr(getattr(runtime,'_impl_obj',None),'_connection',None),'_transport',None)
        process=getattr(process,'_proc',None)
        if process is None:
            self.enabled=False
            self.disabled_reason='qq_browser_cleanup_unconfirmed'
        if process is not None:
            import psutil
            try:
                owned=psutil.Process(process.pid)
                children=owned.children(recursive=True)
                for child in reversed(children):
                    try:child.kill()
                    except psutil.NoSuchProcess:pass
                owned.kill()
                _,alive=await asyncio.to_thread(psutil.wait_procs,[*children,owned],timeout=self.cleanup_seconds)
                if alive:
                    self.enabled=False
                    self.disabled_reason='qq_browser_cleanup_unconfirmed'
            except psutil.NoSuchProcess:
                # The missing driver alone does not prove orphan children stopped.
                self.enabled=False
                self.disabled_reason='qq_browser_cleanup_unconfirmed'
            except psutil.Error:
                self.enabled=False
                self.disabled_reason='qq_browser_cleanup_unconfirmed'
        if runtime is not None:await self._bounded_close(runtime.stop())

    def _recover_after_cleanup(self):
        """Re-enable after an unconfirmed cleanup once this process has no live children.

        Disabling on an unconfirmed cleanup keeps orphaned Chromium from piling up on a
        small server; once those processes are gone it must not leave every later reply
        as text until someone restarts the service. Any live child keeps it disabled.
        """
        if self.enabled or self.disabled_reason!='qq_browser_cleanup_unconfirmed':return
        import psutil
        try:children=psutil.Process().children(recursive=True)
        except psutil.Error:return
        for child in children:
            try:
                if child.status()!=psutil.STATUS_ZOMBIE:return
            except psutil.NoSuchProcess:continue
            except psutil.Error:return
        self.enabled=True
        self.disabled_reason=None

    def _unchanged(self, name, paths, compute):
        """compute() again only when a file's size, mtime, inode or type (lstat) changes.

        Hashing the build and the CJK font on every render blocked the API's event loop
        for tens of milliseconds; any replacement, including one by a link, still re-runs it.
        """
        signature=[]
        for path in paths:
            try:
                info=os.lstat(path)
                signature.append((str(path),info.st_size,info.st_mtime_ns,info.st_ino,info.st_mode))
            except OSError:
                signature.append((str(path),None))
        cached=self._memo.get(name)
        if cached and cached[0]==signature:return cached[1]
        value=compute()
        self._memo[name]=(signature,value)
        return value

    def _build(self):
        if not (self.dist/SHEET_PAGE).is_file():raise RenderingUnavailable('qq_browser_build_unavailable')
        files = [self.dist/SHEET_PAGE, *sorted((self.dist/'assets').glob('*')),self.dist/'render-font.woff2',self.dist/'render-font.json']
        def digest_files():
            digest=hashlib.sha256()
            for path in files:
                # The build names a font after its contents, and there are hundreds of them.
                if path.is_file():digest.update(path.name.encode());digest.update(str(path.stat().st_size).encode() if path.suffix=='.woff2' and path.parent.name=='assets' else path.read_bytes())
            return digest.hexdigest()
        return self._unchanged('build',files,digest_files)

    def _check_font(self):
        def check():
            self._font()  # Actual CJK glyph validation, not fonts.check() fallback.
            return True
        self._unchanged('font_check',[Path(self.font_path)],check)

    def _font_resource(self):
        return self._unchanged('font_resource',[Path(self.font_path),self.dist/'render-font.woff2',self.dist/'render-font.json'],
                               self._verified_font_resource)

    def _verified_font_resource(self):
        """Use only a prepared complete-font sidecar bound to the original.

        Missing/stale/unsafe preparation always retains the configured font;
        no conversion dependency, payload glyph selection or extra I/O exists.
        """
        original=Path(self.font_path)
        fallback=(original,'font/ttf')
        woff=self.dist/'render-font.woff2';manifest=self.dist/'render-font.json'
        keys={'schema_version','source_sha256','woff2_sha256','source_bytes','woff2_bytes','glyph_count',
            'cmap_sha256','glyph_order_sha256','hmtx_sha256','outline_tag','outline_sha256','fonttools_version'}
        try:
            if any(not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(self.dist.resolve()) for path in (woff,manifest)):return fallback
            if manifest.stat().st_size>4096 or not 0<woff.stat().st_size<=64*1024*1024:return fallback
            info=json.loads(manifest.read_text(encoding='utf-8'))
            if not isinstance(info,dict) or set(info)!=keys or type(info['schema_version']) is not int or info['schema_version']!=1:return fallback
            if any(type(info[key]) is not int or info[key]<=0 for key in ('source_bytes','woff2_bytes','glyph_count')):return fallback
            if info['outline_tag'] not in ('CFF ','CFF2') or not isinstance(info['fonttools_version'],str) or not re.fullmatch(r'[0-9.]+',info['fonttools_version']):return fallback
            if any(not isinstance(info[key],str) or not re.fullmatch('[0-9a-f]{64}',info[key]) for key in ('source_sha256','woff2_sha256','cmap_sha256','glyph_order_sha256','hmtx_sha256','outline_sha256')):return fallback
            raw=original.read_bytes();encoded=woff.read_bytes()
            if len(raw)!=info['source_bytes'] or len(encoded)!=info['woff2_bytes'] or encoded[:4]!=b'wOF2':return fallback
            if hashlib.sha256(raw).hexdigest()!=info['source_sha256'] or hashlib.sha256(encoded).hexdigest()!=info['woff2_sha256']:return fallback
            return woff,'font/woff2'
        except (OSError,ValueError,TypeError):return fallback

    async def _start(self):
        if self._browser is not None and self._browser.is_connected(): return
        if self._playwright is not None:
            await self._recycle()
            if not self.enabled:raise RenderingUnavailable('qq_browser_cleanup_failed')
        try:
            from playwright.async_api import async_playwright
            self._playwright=await async_playwright().start()
            # The first capture of a new browser often waited over a second for the separate drawing process.
            # Drawing in software has no such wait, and a server has no graphics card to lose.
            options={'headless':True,'args':['--disable-gpu']}
            if sys.platform=='linux':options['chromium_sandbox']=True
            if self.executable_path:options['executable_path']=self.executable_path
            self._browser=await self._playwright.chromium.launch(**options)
            self._launched_at=time.monotonic()
        except Exception:raise RenderingUnavailable('qq_browser_runtime_unavailable') from None

    def cache_key(self, scope, result):
        base=super().cache_key(scope,result)
        font=Path(self.font_path)
        font_hash=self._unchanged('font_hash',[font],lambda:hashlib.sha256(font.read_bytes()).hexdigest() if font.is_file() else 'missing')
        from .render_snapshot import asset_requests
        snapshot=result.payload.get('render_snapshot')
        assets=[(url,mode,self.asset_cache.url_fingerprint(url,**mode_options(mode)))
                for url,mode in asset_requests(snapshot)] if self.asset_cache is not None else []
        # A scene that has been downloaded since must replace the stand-in of an earlier picture.
        if snapshot is not None:assets.append(self._kept_art())
        return hashlib.sha256(json.dumps([base,self._build(),font_hash,assets,'shared-vue-v1']).encode()).hexdigest()

    async def render_summary_async(self, scope, result, *, budget_seconds):
        deadline=time.monotonic()+min(10,budget_seconds)
        snapshot=result.payload.get('render_snapshot')
        if snapshot is None:raise RenderingUnavailable('qq_browser_shared_content_unavailable')
        self._recover_after_cleanup()
        if not self.enabled:raise RenderingUnavailable(self.disabled_reason or 'qq_browser_disabled')
        snapshot=validate_snapshot(snapshot)
        self._check_font()
        key=self.cache_key(scope,result)
        with self.lock:
            cached=self.cache.get(key)
            if cached and cached[1]>time.monotonic():
                if (timing:=RENDER_TIMING.get()) is not None:timing['render_cache']='hit'
                return cached[2]
            generation=self.generation
        return await self._render_a(scope,result,snapshot,deadline,key,generation)

    def memory_report(self):
        """Whole MiB and hours only: the service cgroup, this process and its browser descendants."""
        report={}
        group=_cgroup_dir()
        if group is not None:
            for key,name,stat in (('cgroup_mb','memory.current',None),('anon_mb','memory.stat','anon'),
                                  ('swap_mb','memory.swap.current',None),('high_mb','memory.high',None)):
                value=_cgroup_value(group,name,stat)
                if value is not None:report[key]=value//MIB
        try:
            import psutil
            own=psutil.Process()
            report['api_rss_mb']=own.memory_info().rss//MIB
            total=0
            for child in own.children(recursive=True):
                try:total+=child.memory_info().rss
                except psutil.Error:pass
            report['children_rss_mb']=total//MIB
        except Exception:
            pass
        if self._launched_at is not None:report['browser_age_h']=round((time.monotonic()-self._launched_at)/3600,1)
        return report

    def recycle_due(self, report=None):
        """'age' or 'memory' when the running browser should be replaced; None otherwise."""
        if self._browser is None or self._launched_at is None:return None
        age=time.monotonic()-self._launched_at
        if age>=RECYCLE_AGE_SECONDS:return 'age'
        # Resident plus swapped memory (page cache is reclaimable and does not count);
        # a fresh browser is not replaced again for memory within the first hour.
        report=self.memory_report() if report is None else report
        used,high=(report.get('anon_mb') or 0)+(report.get('swap_mb') or 0),report.get('high_mb')
        if high and age>=RECYCLE_MEMORY_MIN_AGE_SECONDS and used>=high*RECYCLE_MEMORY_RATIO:return 'memory'
        return None

    async def refresh_browser(self):
        """Replace the browser with a warmed one. Callers hold the render queue lock."""
        await self._recycle()
        return await self.prewarm()

    async def aclose(self):
        await self._recycle()
