"""Whitelisted display projections for the picture page.

Account scopes/authorization versions remain solely in the renderer envelope.
No raw cached account payload, credentials, source HTML, or user paths reach DOM.
"""
from .assets import safe_event_url,safe_public_url
from .commands import GAME_NAMES, mask_links
from .browser_rendering import validate_snapshot
from .rendering import RenderingUnavailable
from dataclasses import replace
from datetime import datetime
import re
import unicodedata
from urllib.parse import urlsplit,unquote,parse_qs

CALENDAR = frozenset('name category start_at end_at start_date end_date start_precision end_precision end_estimated end_basis start_text end_text time_text source_name source_title source_post_id source_url source_stale fetched_at version version_metadata phase phases cross_version'.split())
CALENDAR |= frozenset('image_urls image_url banner source article_id version_id permanent start_estimated start_basis start_date_precision start_source date_source post_id title url published_at'.split())
CALENDAR |= frozenset(('own_images','aliases'))
# The page and the cache need a bounded number of pictures per event, like sources/event_pictures.py.
MAX_OWN_IMAGES = 3
VERSION = frozenset('image_urls image_url banner version_id source source_url source_post_id article_id id game server status start_at end_at start_date end_date start_precision end_precision start_text end_text fetched_at source_stale coverage diagnostics sources start_source end_source post_id title url source_name published_at'.split())
# Existing public article builders: WuWa announcements, Tajiduo _post_url,
# endfield_public.NEWS_URL and sources.bilibili dynamic links. These anchors
# never become image prefetch URLs and do not broaden assets.ALLOWED_HOSTS.
ARTICLE_HOSTS = frozenset(('www.kurobbs.com','bbs.tajiduo.com','www.tajiduo.com','endfield.hypergryph.com','t.bilibili.com'))


def _clean_text(value):
    """Pure text cleaning; typed field bounds are enforced by display_text."""
    text=re.sub(r'(?<!\d)\d{7,}(?!\d)','***',str(value))
    text=mask_links(text)
    text=re.sub(r'<@[^>]*>','',text)
    text=''.join(char for char in text if char=='\n' or not unicodedata.category(char).startswith('C')).strip()
    text=re.sub(r'(?:[A-Za-z]:[\\/]|/(?:home|Users|private|data)/)[^\s，；]+','[路径已隐藏]',text)
    return text


def display_text(value,limit=8000):
    # Match user-text sanitization without safe_text's 1800-character reply
    # window: complete source strings are retained or explicitly rejected.
    text=_clean_text(value)
    if len(text)>limit:raise RenderingUnavailable('qq_browser_data_limit')
    return text


def safe_article_url(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or not value.isascii() or re.search(r'[\s\\\x00-\x1f\x7f]',value):return None
    try:
        url=urlsplit(value)
        path=unquote(url.path)
        if url.scheme not in ('http','https') or url.hostname not in ARTICLE_HOSTS or url.username or url.password or url.port not in (None,80,443):return None
        if url.hostname=='www.tajiduo.com':
            return value if (url.scheme=='https' and url.port in (None,443) and url.path=='/bbs/index.html'
                and not url.query and re.fullmatch(r'/post\?postId=[0-9]+',url.fragment)) else None
        if url.query or url.fragment or not path.startswith('/') or re.search(r'[\s\\\x00-\x1f\x7f:%]',path) or any(part in ('.','..') for part in path.split('/')):return None
        return value
    except (ValueError,UnicodeError):return None


def own_image(value):
    """An event's own picture: an official address, its publisher's cut, or a name from web_art.json."""
    if isinstance(value,str) and (found:=re.fullmatch(r'/api/art/([a-z0-9_-]{1,80})\.webp',value)):
        from game_assistant.web_art import NAMES
        return value if found[1] in NAMES else None
    return safe_event_url(value)


def project(value, allowed, *, depth=0):
    if depth>14:return None
    if isinstance(value,dict):
        out={}
        for key,child in value.items():
            if key not in allowed:continue
            if key=='image_urls' and isinstance(child,list):
                out[key]=[url for item in child if (url:=safe_public_url(item))]
            elif key=='own_images' and isinstance(child,list):
                out[key]=[url for item in child if (url:=own_image(item))][:MAX_OWN_IMAGES]
            elif key=='banner':out[key]=safe_public_url(child)
            elif key.endswith('_url'):out[key]=safe_public_url(child)
            elif key=='version_metadata':out[key]=project(child,VERSION,depth=depth+1)
            else:out[key]=project(child,allowed,depth=depth+1)
        return out
    if isinstance(value,list):
        # Oversized input fails validation; never silently declare truncation complete.
        return [project(item,allowed,depth=depth+1) for item in value]
    if value is None or type(value) in (str,bool,int,float):return value
    return None


def metadata(snapshot,payload):
    # Public results judge staleness by the sources that supplied rows; derive it only when absent.
    stale=getattr(snapshot,'stale',None)
    if type(stale) is not bool:stale=snapshot.state not in ('ok','success')
    return {'payload':payload,'fetched_at':snapshot.fetched_at,'state':snapshot.state,'complete':snapshot.complete,'stale':stale}


def snapshot(kind,game,data,now,page,title,command):
    # Minutes only, like the page shows: the snapshot is part of the image cache key,
    # and a microsecond clock made every request a cache miss.
    return validate_snapshot({'schema_version':1,'kind':kind,'game':game or 'all','display_data':data,
        'as_of':now.replace(second=0,microsecond=0).isoformat(),'page':page,'title':title,'next_command':command,'theme':'light'})


def _artwork_pictures(row):
    if not isinstance(row,dict):return []
    candidates=[row.get('banner'),row.get('cover_url'),row.get('image_url')]
    for key in ('image_urls','images'):
        if isinstance(row.get(key),list):candidates.extend(row[key])
    return list(dict.fromkeys(url for item in candidates if (url:=safe_public_url(item))))


def _source_key(value):
    if (not isinstance(value,str) or len(value)>2048 or not value.isascii()
        or re.search(r'[\s\\\x00-\x1f\x7f]',value)):return None
    try:
        url=urlsplit(value)
        if url.scheme!='https' or url.username or url.password or url.port not in (None,443):return None
        if url.hostname=='www.tajiduo.com':
            post=re.fullmatch(r'/post\?postId=([0-9]+)',url.fragment)
            return 'tajiduo:'+post[1] if post and url.path=='/bbs/index.html' and not url.query else None
        if url.fragment:return None
        if url.hostname=='bbs-api.tajiduo.com' and url.path=='/bbs/wapi/getPostFull':
            query=parse_qs(url.query)
            post=query.get('postId',[])
            if set(query)=={'postId'} and len(post)==1 and re.fullmatch(r'[0-9]+',post[0]):return 'tajiduo:'+post[0]
            return None
        if url.query:return None
        post=re.fullmatch(r'/forum/post/([0-9]+)/?',url.path) if url.hostname=='bbs.tajiduo.com' else None
        if post:return 'tajiduo:'+post[1]
        return safe_article_url(value)
    except (ValueError,UnicodeError):return None


def _same_artwork_source(ref,article):
    if not isinstance(ref,dict) or not isinstance(article,dict):return False
    if ref.get('source') and article.get('source') and ref['source']!=article['source']:return False
    raw_source=ref.get('source_url') or ref.get('url')
    source=_source_key(raw_source)
    if raw_source and not source:return False
    links=[article.get('url')]
    if isinstance(article.get('original_links'),list):
        links.extend(link.get('url') for link in article['original_links'] if isinstance(link,dict))
    article_urls=[key for url in links if (key:=_source_key(url))]
    if source and source in article_urls:return True
    if source and article_urls:return False
    def identifier(value):
        return str(value) if type(value) in (str,int) and re.fullmatch(r'[A-Za-z0-9_-]{1,128}',str(value)) else None
    identity=identifier(ref.get('source_post_id') or ref.get('article_id') or ref.get('post_id'))
    return bool(identity and any(identifier(article.get(key))==identity for key in ('id','article_id','post_id')))


def events_with_artwork(row,articles,game=None):
    """Join only explicit cached source ownership; never use dates or nearby titles.

    A reviewed NTE calendar crop (calendar_art) comes first: it is the one
    picture that belongs to that activity alone."""
    from .calendar_art import CALENDAR_ART
    if not isinstance(row.payload,list):return row
    news=articles.payload if isinstance(articles.payload,list) else []
    versions=getattr(row,'version_metadata',None)
    # Cached source indexes keep large calendars from repeatedly parsing every
    # article URL for every event. Ownership still gets checked on candidates.
    by_url={};by_id={}
    def identifier(value):
        return str(value) if type(value) in (str,int) and re.fullmatch(r'[A-Za-z0-9_-]{1,128}',str(value)) else None
    for article in news:
        if not isinstance(article,dict):continue
        links=[article.get('url')]
        if isinstance(article.get('original_links'),list):links.extend(link.get('url') for link in article['original_links'] if isinstance(link,dict))
        for key in dict.fromkeys(key for link in links if (key:=_source_key(link))):by_url.setdefault(key,[]).append(article)
        for identity in dict.fromkeys(identifier(article.get(key)) for key in ('id','article_id','post_id')):
            if identity:by_id.setdefault(identity,[]).append(article)
    def linked_pictures(ref):
        if not isinstance(ref,dict):return []
        url=_source_key(ref.get('source_url') or ref.get('url'))
        identity=identifier(ref.get('source_post_id') or ref.get('article_id') or ref.get('post_id'))
        candidates=[*by_url.get(url,[]),*by_id.get(identity,[])]
        return [image for article in candidates if _same_artwork_source(ref,article) for image in _artwork_pictures(article)]
    events=[]
    for event in row.payload:
        if not isinstance(event,dict):events.append(event);continue
        crop=CALENDAR_ART.match_event(event,game)
        images=[crop] if crop else []
        images.extend(_artwork_pictures(event))
        images.extend(linked_pictures(event))
        version=str(event.get('version_id') or event.get('version') or '')
        for meta in (event.get('version_metadata'),versions):
            if not isinstance(meta,dict) or not version or str(meta.get('id') or meta.get('version_id') or '')!=version:continue
            images.extend(_artwork_pictures(meta))
            images.extend(linked_pictures(meta.get('start_source')))
        events.append({**event,'image_urls':list(dict.fromkeys(images))} if images else dict(event))
    return replace(row,payload=events)


def _event_data(snapshots):
    games=[];output={}
    for game,row in snapshots.items():
        games.append({'game_id':game,'display_name':GAME_NAMES[game]})
        data=metadata(row,project(row.payload,CALENDAR))
        version=getattr(row,'version_metadata',None)
        if version is not None:data['version_metadata']=project(version,VERSION)
        output[game]={'events':data}
    return {'games':games,'snapshots':output}


def calendar_snapshot(snapshots,now,page=1):
    command=(GAME_NAMES[next(iter(snapshots))]+' ' if len(snapshots)==1 else '')+'日历'
    return snapshot('calendar',next(iter(snapshots)) if len(snapshots)==1 else 'all',_event_data(snapshots),now,page,'活动日历 · 版本汇总',command)


def overview_snapshot(cards,missing,events,now,page=1,*,game=None):
    """``cards`` from overview.py and every event of these games; the few that are shown carry ``shown``.

    With ``game`` it is the picture of that game alone."""
    from . import overview
    from .event_views import normalized
    rows={game:replace(row,payload=[{**{key:value for key,value in item.items() if key!='display_title'},'name':item['display_title']} for item in normalized(row.payload)])
          if row.payload is not None else row for game,row in events.items()}
    data=_event_data(rows)
    payloads={game:value['events']['payload'] for game,value in data['snapshots'].items()}
    picked=overview.first_ends(payloads,now) if game else overview.near_events(payloads,now)
    def key(row):return tuple(overview.boundary(row,side) for side in ('start','end'))
    for owner,_,_,chosen in picked:
        # A source may list an event twice; the page keeps the better one, so both are marked.
        for row in payloads[owner]:
            if row is chosen or row.get('name')==chosen.get('name') and key(row)==key(chosen):row['shown']=True
    name=GAME_NAMES.get(game,'我的')
    value=snapshot('summary' if game else 'overview',game,{'cards':[overview.clean_card(card) for card in cards],'missing':overview.clean_missing(missing),**data},now,page,name,name)
    return value,picked


def news_snapshot(content,now,page=1):
    games=[source['game_id'] for source in content['sources']]
    command=(GAME_NAMES[games[0]]+' ' if len(games)==1 else '')+'公告'
    return snapshot('news',games[0] if len(games)==1 else 'all',content,now,page,command.replace(' ',''),command)


def character_snapshot(game,content,now,page=1,*,command):
    """The picture of one character, made by role_sheet.role_content."""
    from .role_sheet import clean
    content=clean(content)
    return snapshot('role',game,content,now,page,GAME_NAMES[game]+' '+(content['entry'].get('name') or '角色')[:64],command)


def roster_snapshot(game,content,now,page=1):
    """The picture of all characters, made by role_sheet.roster_content."""
    command=GAME_NAMES[game]+' 角色'
    return snapshot('roster',game,content,now,page,command,command)


def draw_snapshot(kind,game,content,now,page=1,*,command):
    """The picture of the pulls, the plan or a trial, made by pull_sheet and draw_decision."""
    title={'pulls':'抽卡','plan':'抽卡规划','trial':'试抽'}[kind]
    return snapshot(kind,game,content,now,page,GAME_NAMES[game]+' '+title,command)


def report_snapshot(kind,game,content,now,page=1,*,command):
    """A picture of report_sheet.SHAPES, made by wuwa_sheet, nte_sheet or endfield_sheet."""
    from .report_sheet import WORDS
    return snapshot(kind,game,content,now,page,GAME_NAMES[game]+' '+WORDS[kind],command)


def account_snapshot(content,now,page=1):
    return snapshot('account','all',content,now,page,'账号','账号')


def tip_snapshot(card,now,page=1,*,command='帮助'):
    """The picture of a notice made by tips.tip."""
    return snapshot('tip',card['game'],card.content,now,page,card.content['title'],command)


def help_snapshot(now,page=1):
    """The lines of the command registry in its order; nothing about anyone's account."""
    from .commands import REGISTRY
    from .public_asset_catalog import CATALOG
    sections={}
    for entry in REGISTRY:
        if not entry.section:continue
        line={'syntax':entry.syntax,'text':entry.description}
        if len(entry.games)==1:line['game']=entry.games[0]
        sections.setdefault(entry.section,[]).append(line)
    return snapshot('help','all',{'sections':[{'title':title,'lines':lines} for title,lines in sections.items()],
        'portrait_url':CATALOG['games']['endfield']['portrait'].get('洁尔佩塔')},now,page,'指令','帮助')


def _event_requests(node):
    """One event's own pictures, else those of its notice. A picture that several events carry is the
    cover of a version: it says nothing about one of them, so the page shows a scene instead."""
    now=datetime.fromisoformat(node['as_of'])
    for games in node['display_data']['snapshots'].values():
        rows=[row for row in games['events']['payload'] or [] if isinstance(row,dict)] if isinstance(games['events']['payload'],list) else []
        names={}
        for row in rows:
            for url in row.get('image_urls') or []:names.setdefault(url,set()).add(row.get('name'))
        for row in rows:
            try:ended=bool(row.get('end_at')) and datetime.fromisoformat(row['end_at'])<=now
            except (TypeError,ValueError):ended=False
            if ended:continue
            own=row.get('own_images') or []
            if node['kind'] in ('overview','summary') and not row.get('shown'):continue
            for url in own or [url for url in row.get('image_urls') or [] if len(names[url])==1][:1]:
                if (safe:=safe_event_url(url)):yield safe,'event'


def asset_requests(node):
    """(address, cache mode) of every picture this snapshot may show, one per address.

    Only the whitelisted display projection is read: public entity names and reviewed catalogue
    addresses, never account IDs or guessed URLs.
    """
    data=node['display_data']
    if node['kind'] in ('role','roster'):
        from . import role_sheet
        yield from dict.fromkeys((role_sheet.role_requests if node['kind']=='role' else role_sheet.roster_requests)(node['game'],data))
        return
    if node['kind'] in ('pulls','plan','trial'):
        from . import draw_sheet
        yield from dict.fromkeys(draw_sheet.requests(node['game'],node['kind'],data))
        return
    from . import report_sheet
    if node['kind'] in report_sheet.SHAPES:
        yield from dict.fromkeys(report_sheet.requests(data))
        return
    if node['kind']=='guide':
        from .guides import picture_requests
        yield from dict.fromkeys(picture_requests(data['guide']))
        return
    portraits=[data.get('portrait_url'),*(card.get('portrait_url') for card in data.get('cards',[]))]
    covers=[row['cover_url'] for row in data.get('articles',[]) if row['cover_url']]
    yield from dict.fromkeys((*((url,'event') for url in covers),*((url,'portrait') for item in portraits if (url:=safe_public_url(item))),*(_event_requests(node) if 'snapshots' in data else ())))
