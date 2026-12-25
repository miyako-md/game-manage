"""Long images on the existing authorized, bounded browser renderer: the redesigned page or the A layout."""
import asyncio,base64,hashlib,json,mimetypes,re,time,uuid
from io import BytesIO
from urllib.parse import urlsplit,unquote
from PIL import Image
from .assets import mode_options,safe_event_url,safe_public_url
from .rendering import RENDER_TIMING,RenderedImage,RenderingUnavailable,RenderingPageUnavailable,elapsed_ms
from .long_image_encoding import encode,encode_sheet

ORIGIN='https://render.invalid'
FORMER_PAGE,SHEET_PAGE='render-a.html','render-b.html'
SHEET_ELEMENT={FORMER_PAGE:'.lab-sheet',SHEET_PAGE:'.qq-sheet'}
# The smallest text of the redesigned pictures, in pixels.
MIN_FONT=26
ART_ADDRESS=re.compile(r'/art/(event/)?([a-z0-9_-]{1,80})\.webp')
ART_EVENT_EDGE=640
# About 100 KB each.
EVENT_ART_KEPT=32
# Chromium and Playwright keep something of every picture a page was given. After this many
# images the page is closed, and the next render opens a fresh one.
PAGE_IMAGES=30
# Only these mean the browser itself is gone; any other known failure closes just the page.
BROWSER_FAILURES=frozenset(('qq_browser_runtime_unavailable','qq_browser_cleanup_failed'))

def event_art(data):
    """A scene at the size an event shows it: the browser would keep the full 1600 pixels decoded."""
    with Image.open(BytesIO(data),formats=('WEBP',)) as image:
        image.thumbnail((ART_EVENT_EDGE,ART_EVENT_EDGE),Image.Resampling.LANCZOS)
        output=BytesIO();image.convert('RGB').save(output,'JPEG',quality=92,subsampling=0)
    return output.getvalue()


def layout_codes(state):
    """Why a page was refused, for the log: fixed words of the layout check, never what the picture says."""
    codes={str(issue.get('type')) for issue in state.get('layout_details') or [] if isinstance(issue,dict)}
    codes|={name.replace('_','-') for name in ('overflow','bad_names') if state.get(name)}
    if state.get('state')=='failed':codes.add('page-failed')
    if type(state.get('min_font')) in (int,float) and state['min_font']<MIN_FONT:codes.add('small-text')
    return ','.join(sorted(code for code in codes if re.fullmatch(r'[a-z-]{1,40}',code)))


class AImageRenderer:
    @staticmethod
    def _entry(snapshot):
        from .render_snapshot import SHEET_KINDS
        return SHEET_PAGE if snapshot['kind'] in SHEET_KINDS else FORMER_PAGE

    def _kept_art(self):
        return sorted(name for name in self.art.names if self.art.kept(name)) if self.art is not None else []

    async def _fulfill_art(self,request,event,name):
        path=self.art.kept(name) if self.art is not None else None
        data=self._event_art.get(path.name) if path is not None and event else None
        if path is not None and data is None:
            data=await asyncio.to_thread(self.art.read,name)
            try:
                if data is not None and event:data=await asyncio.to_thread(event_art,data)
            except (OSError,ValueError,SyntaxError):data=None
            if data is not None and event:
                self._event_art[path.name]=data
                while len(self._event_art)>EVENT_ART_KEPT:self._event_art.popitem(last=False)
        if data is None:
            self._a_asset_misses.append(hashlib.sha256(name.encode()).hexdigest())
            return await request.abort()
        await request.fulfill(body=data,content_type='image/jpeg' if event else 'image/webp')

    def _a_is_open(self,entry):
        return self._a_page is not None and not self._a_page.is_closed() and self._a_loaded==entry and self._a_build==self._build()

    async def _a_ready(self):
        """Open the page this render needs, or join the opening that is already under way.

        The renderer owns the opening. A reply that runs out of time leaves it running for the next one:
        stopping Playwright half-way left a driver process nobody could end, which switched images off.
        """
        entry=self._a_entry or FORMER_PAGE
        while self._opening is not None and not self._opening.done():await asyncio.wait({self._opening})
        if self._a_is_open(entry):return
        self._opening=asyncio.create_task(self._a_open(entry))
        # Nobody may be waiting any more when it fails; the next render then opens again.
        self._opening.add_done_callback(lambda task:None if task.cancelled() else task.exception())
        await asyncio.shield(self._opening)

    def needs_opening(self,snapshot):
        """Whether a render of this snapshot would first have to open its page."""
        self._recover_after_cleanup()
        entry=self._entry(snapshot)
        return self.enabled and self.template=='a' and (self.dist/entry).is_file() and not self._a_is_open(entry)

    async def open_for(self,snapshot):
        """Open the page before the render that needs it. Callers hold the render queue lock."""
        self._a_entry=self._entry(snapshot)
        self._a_images={};self._a_forbidden=[];self._a_asset_misses=[]
        await self._a_ready()

    async def _a_open(self,entry):
        build=self._build()
        self._a_build=self._a_loaded=None
        # One page at a time: the other one is closed with its context before this one opens.
        if self._a_context is not None:
            if not await self._bounded_close(self._a_context.close()):await self._recycle()
        await self._start()
        self._a_context=await self._browser.new_context(viewport={'width':1080,'height':1000},device_scale_factor=1,
            locale='zh-CN',timezone_id='Asia/Shanghai',reduced_motion='reduce',service_workers='block',accept_downloads=False)
        async def route(request):
            url=request.request.url;parts=urlsplit(url)
            if request.request.method!='GET' or request.request.resource_type in ('fetch','xhr','websocket'):
                self._a_forbidden.append('active_request');return await request.abort()
            if url==ORIGIN+'/render-font.ttf':
                font,kind=self._font_resource();return await request.fulfill(path=str(font),content_type=kind)
            if parts.scheme=='https' and parts.netloc=='render.invalid' and not parts.query and not parts.fragment:
                relative=unquote(parts.path)
                if entry==SHEET_PAGE and request.request.resource_type=='image' and (art:=ART_ADDRESS.fullmatch(relative)):
                    return await self._fulfill_art(request,bool(art[1]),art[2])
                if relative=='/'+entry or relative.startswith('/assets/'):
                    file=(self.dist/relative.lstrip('/')).resolve()
                    if file.is_relative_to(self.dist.resolve()) and file.is_file() and file.suffix in ('.html','.js','.css','.woff2','.png','.webp','.svg'):
                        return await request.fulfill(body=file.read_bytes(),content_type=mimetypes.guess_type(file.name)[0] or 'application/octet-stream',headers={'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src https: data:; connect-src 'none'; frame-src 'none'; base-uri 'none'"})
            safe=safe_event_url(url) if entry==SHEET_PAGE else safe_public_url(url)
            png=self._a_images.get(safe) if safe else None
            if png is not None and request.request.resource_type=='image':return await request.fulfill(body=png,content_type='image/png')
            if safe and request.request.resource_type=='image':self._a_asset_misses.append(hashlib.sha256(safe.encode()).hexdigest())
            if request.request.resource_type!='image':self._a_forbidden.append('external_or_unexpected_resource')
            await request.abort()
        await self._a_context.route('**/*',route)
        self._a_page=await self._a_context.new_page()
        await self._a_page.goto(f'{ORIGIN}/{entry}',wait_until='domcontentloaded')
        self._a_session=await self._a_context.new_cdp_session(self._a_page)
        self._a_build=build;self._a_loaded=entry;self._a_drawn=0

    async def prewarm(self):
        """Launch Chromium and load the render page before the first reply; False when not configured."""
        self._recover_after_cleanup()
        if not self.enabled or self.template!='a' or any(not (self.dist/name).is_file() for name in SHEET_ELEMENT):return False
        self._a_entry=SHEET_PAGE
        self._a_images={};self._a_forbidden=[];self._a_asset_misses=[]
        try:await self._a_ready()
        except BaseException:
            await self._recycle()
            raise
        return True

    async def _a_close_page(self):
        """Drop the page (the next render opens a fresh context) but keep the browser running."""
        if self._opening is not None and not self._opening.done():return  # still opening: the next render uses it
        page=self._a_page
        self._a_page=self._a_session=None;self._a_build=self._a_loaded=None
        if page is not None and not page.is_closed() and not await self._bounded_close(page.close()):await self._recycle()

    async def _a_encode(self,png,*,optimize_transfer=False,sheet=False):
        # A cancelled HTTP caller cannot release the queue while its owned
        # Pillow worker is still consuming CPU/memory in another thread.
        options={'optimize_transfer':True} if optimize_transfer else {}
        task=asyncio.create_task(asyncio.to_thread(encode_sheet,png,self.max_bytes) if sheet else asyncio.to_thread(encode,png,True,self.max_bytes,**options))
        try:return await asyncio.shield(task)
        except asyncio.CancelledError:
            await asyncio.gather(task,return_exceptions=True)
            raise

    async def _render_a(self,scope,result,snapshot,deadline,key,generation):
        if snapshot['page']!=1:raise RenderingPageUnavailable(snapshot['page'],1)
        entry=self._a_entry=self._entry(snapshot);sheet=entry==SHEET_PAGE
        if not (self.dist/entry).is_file():raise RenderingUnavailable('qq_browser_build_unavailable')
        from .render_snapshot import asset_requests
        modes={};priority={'icon':0,'portrait':1,'artwork':2,'event':2}
        for url,mode in asset_requests(snapshot):
            if priority[mode]>=priority.get(modes.get(url),-1):modes[url]=mode
        self._a_images={};self._a_forbidden=[];self._a_asset_misses=[]
        if self.asset_cache is not None:
            for url,mode in modes.items():
                png=self.asset_cache.get_url_png(url,**mode_options(mode))
                if png is not None:self._a_images[url]=png
        # Phase timings (ms) and counts only: no URLs, names or snapshot content.
        timing=RENDER_TIMING.get()
        if timing is None:timing={}
        timing.update(render_cache='miss',images=len(modes),images_cached=len(self._a_images))
        self.last_state={'timing':timing}
        try:
            async with asyncio.timeout(max(.001,deadline-time.monotonic())):
                started=time.monotonic()
                timing['browser']=('cold' if self._browser is None or not self._browser.is_connected() else
                                   'warm' if self._a_is_open(entry) else 'page')
                await self._a_ready()
                timing['ready_ms']=elapsed_ms(started);started=time.monotonic()
                fingerprint=hashlib.sha256(json.dumps(snapshot,sort_keys=True,ensure_ascii=False).encode()).hexdigest();job=uuid.uuid4().hex
                await self._a_page.evaluate('(input)=>window.mountLongRender(input)',{'snapshot':snapshot,'asset_urls':list(modes),'job_id':job,'input_fingerprint':fingerprint,
                    # The redesigned page picks among what can really be shown, so nothing is asked for in vain.
                    **({'images':list(self._a_images),'art':self._kept_art()} if sheet else {})})
                state=await self._a_page.evaluate('window.__LONG_RENDER_STATE__');self.last_state={**state,'asset_miss_hashes':self._a_asset_misses[:],'timing':timing}
                timing['mount_ms']=elapsed_ms(started);timing['image_misses']=len(self._a_asset_misses)
                if (codes:=layout_codes(state)):timing['layout']=codes
                if self._a_forbidden or state.get('state')!='ready' or state.get('job_id')!=job or state.get('input_fingerprint')!=fingerprint:raise RenderingUnavailable('qq_browser_not_ready')
                width,height=state.get('width'),state.get('height')
                if type(width) is not int or type(height) is not int or not 0<width<=1080 or not 0<height<=16000 or width*height>self.max_pixels:raise RenderingUnavailable('qq_image_pixel_limit')
                if state.get('overflow') or state.get('layout_issues') or state.get('bad_names'):raise RenderingUnavailable('qq_browser_not_ready')
                if sheet and (type(state.get('min_font')) not in (int,float) or state['min_font']<MIN_FONT):raise RenderingUnavailable('qq_browser_not_ready')
                timing.update(width=width,height=height);started=time.monotonic()
                box=await self._a_page.locator(SHEET_ELEMENT[entry]).bounding_box()
                shot=await self._a_session.send('Page.captureScreenshot',{'format':'png','clip':{'x':box['x'],'y':box['y'],'width':width,'height':height,'scale':1},'captureBeyondViewport':True,'fromSurface':True,'optimizeForSpeed':True})
                await self._a_page.evaluate('window.disposeLongRender()')
                raw=base64.b64decode(shot['data']);del shot
                timing['screenshot_ms']=elapsed_ms(started);started=time.monotonic()
                optimize_transfer=snapshot['kind']=='calendar' or any(panel['game']=='endfield' and panel['capability'] in ('honor','record') for panel in snapshot['display_data'].get('panels',[]))
                try:png,encoding=await self._a_encode(raw,optimize_transfer=optimize_transfer,sheet=sheet)
                except ValueError:raise RenderingUnavailable('qq_image_size_limit') from None
                with Image.open(BytesIO(png)) as image:
                    if image.size!=(width,height) or getattr(image,'n_frames',1)!=1:raise RenderingUnavailable('qq_image_pixel_limit')
                timing.update(encode_ms=elapsed_ms(started),bytes=len(png))
                if len(png)>self.max_bytes:raise RenderingUnavailable('qq_image_size_limit')
                self._a_drawn+=1
                if self._a_drawn>=PAGE_IMAGES:await self._a_close_page()
                png=RenderedImage(png,page=1,total_pages=1)
                self.last_state={**self.last_state,'encoding':encoding,'bytes':len(png)}
                with self.lock:
                    if self.generation==generation and self.cache_entries:
                        owner=(scope.user_id,frozenset([scope.account_id]+[s['account_id'] for s in result.payload.get('scopes',[])]))
                        self.cache[key]=(owner,time.monotonic()+self.cache_ttl,png)
                        while len(self.cache)>self.cache_entries:self.cache.popitem(last=False)
                return png
        except (RenderingUnavailable,TimeoutError) as error:
            # Time, layout and size limits concern this input: keep the warm browser.
            if isinstance(error,RenderingUnavailable) and str(error) in BROWSER_FAILURES:await self._recycle()
            else:await self._a_close_page()
            raise
        except BaseException:
            await self._recycle()
            raise
        finally:
            self._a_images={};self._a_forbidden=[]
