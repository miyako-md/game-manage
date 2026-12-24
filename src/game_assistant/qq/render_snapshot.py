"""Whitelisted display projections for the same Vue website components.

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
# Only the calendar itself carries these: the older event panels keep the fields they had.
CALENDAR_SHEET = CALENDAR | {'own_images','aliases'}
# Kinds drawn by the redesigned page (render-b.html); the others use render-a.html. Taking a kind out
# of this set brings its former picture back.
SHEET_KINDS = frozenset(('calendar','overview','help','summary','news','account','tip','role','roster','guide','pulls','plan','trial',
    'lands','combat','income','areas','achievements','houses','cars','teams','regions','challenges','ship','medals'))
# The page and the cache need a bounded number of pictures per event, like sources/event_pictures.py.
MAX_OWN_IMAGES = 3
VERSION = frozenset('image_urls image_url banner version_id source source_url source_post_id article_id id game server status start_at end_at start_date end_date start_precision end_precision start_text end_text fetched_at source_stale coverage diagnostics sources start_source end_source post_id title url source_name published_at'.split())
ROLE = frozenset('schema_version entries id name role_id role_name role_icon_url level breach chain star_level attribute weapon_type_name is_main_role quality element awaken_level mix_level affinity_exp icon_url weapon properties skills city_skills value attributes equipment slot quality_name role role_skin skin_name skin_icon active_branch_id role_attribute_list attribute_name attribute_value weapon_data weapon_icon weapon_name weapon_star_level weapon_effect_name effect_description reson_level main_prop_list skill_list skill active_branch skill_branches type description chain_list unlocked order phantom_data cost equip_phantom_list phantom_prop skill_description quality main_props sub_props fetter_detail first_description second_description triple_description num equip_phantom_attribute_list equip_phantom_add_prop_list is_addition chain_unlock_num total_skill_level'.split())
ROLE |= frozenset('group_type awaken_effects suit description_two description_four conditions activation_count core pie main_properties area substats_complete breakthrough_level buff_name buff_description lbd items title desc assessment score status reason model_version weight_version source formula contributions'.split())
ROLE |= frozenset('formula_text model_fingerprint contribution_id weight unit current_value reference_value factor exact_fraction numerator denominator rounding_adjustment'.split())
ROLE |= frozenset('item_id item_results partial partial_known_total display_mode'.split())
# Built-in default score fields; phantom_id (a public echo resource ID) pairs item_results with echo slots.
ROLE |= frozenset('grade max_value cost origin unofficial attribution phantom_id'.split())
# Role sheets: which stat rows are effective, and the official role art.
ROLE |= frozenset('observation_id effective role_pic_url'.split())
NTE_OVERVIEW = frozenset('id name level quality element awaken_level mix_level affinity_exp icon_url'.split())
GACHA = frozenset('schema_version pools details name id item_id total_draws s_count average guarantee luck_title luck_type lucky_type pity obtained_at total gold_total items gold pool coverage earliest latest imported_at source message failed_pools state total rarity_distribution rank rarity time timestamp quantity reward_name reward_id reward_rank pool_group_id result_type pool_id total_pulls hard_pity_remaining rule_basis as_of latest_record_at basis missing_requirements total_records records counts complete'.split())
GACHA |= frozenset('aggregates five_star_total period_count kind source_time time_basis diagnostics segment_count latest_confirmed continuity_confirmed warnings rule_version up_guarantee count status limit offset'.split())
GACHA |= frozenset('resource_id resource_type reward_type'.split())

# Named business fields used by the corresponding website components. Raw
# evolving dictionaries and account identity fields are never copied wholesale.
COMMON = frozenset('schema_version name title id level value count total current maximum expected_full_at updated_at state complete fetched_at icon_url description type entries items details'.split())
ACCOUNT = COMMON | frozenset('nickname server_name world_level active_days tycoon_level character_count role_total gold_role_total achievement_count achievement_total house_count house_total vehicle_count vehicle_total extra profile unlock level_name next_exp exp_limit achievement_star big_count small_count box_list treasure_box_list phantom_box_list box_name num creat_time'.split())
STAMINA = COMMON | frozenset('city_current city_maximum daily_activity weekly_remaining energy max_energy liveness liveness_max_count weekly_inst_count weekly_inst_count_limit weekly_inst_title store_energy store_energy_limit store_energy_title store_energy_recover_time'.split())
PROGRESS = COMMON | frozenset('completed bronze silver gold categories cur refresh_at progress'.split())
EXPLORATION = COMMON | frozenset('areas country_groups detections by_level progress'.split())
END_FIELD = (COMMON | ACCOUNT | STAMINA | PROGRESS | ROLE) - {'role_id'}
END_FIELD |= frozenset('base stamina operators regions ship achievements main_mission char_count weapon_count avatar_url rarity potential evolve_phase profession property refine_level gem terms collections level_id puzzle_count chest_count piece_count blackbox_count levels puzzles chests equipment_chests pieces blackboxes settlements money money_max medals charId physicalStrength favorability'.split())
CALABASH = COMMON | frozenset('base_catch catch_quality cur_exp max_count phantom_list phantom_name phantom_icon phantom_id quality catch_prob'.split())
RESOURCES = COMMON | frozenset('period kind data total_coin total_star coin_inc star_inc inc coin_list star_list item_list num start_time end_time'.split())
COMBAT = COMMON | ROLE | frozenset('tower hologram slash data star max_star difficulty_list difficulty difficulty_name tower_area_list area_name floor_list floor floor_index floor_name role_list roles role_level challenge_info boss_name boss_level pass_time season_end_at is_unlock challenge_list challenge_name score rank all_score max_score half_list half_name buff_list buff_name buff_description'.split())
ASSETS = COMMON | frozenset('owned_count owned resident_ids furniture base advanced models show_name show_id members role_ids role_name slot role_id rarity image_urls owned_role_names'.split())
# Existing public article builders: WuWa announcements, Tajiduo _post_url,
# endfield_public.NEWS_URL and sources.bilibili dynamic links. These anchors
# never become image prefetch URLs and do not broaden assets.ALLOWED_HOSTS.
ARTICLE_HOSTS = frozenset(('www.kurobbs.com','bbs.tajiduo.com','www.tajiduo.com','endfield.hypergryph.com','t.bilibili.com'))
END_GACHA = GACHA | COMMON | frozenset('key label six_star five_star free gaps pending since_last_six recent_six history pool_name pulls is_free last_sync_at pool_key char_id char_name newest_at oldest_at'.split())
END_REPORT = END_FIELD | frozenset('key label region_count settlement_count report overview training honor available availability observed_at todos remaining percent summary listed_count declared_count known_levels average_level max_level rarity_counts phase_counts items rooms room_count staffed_rooms operator_slots operators_available settlements_available officer_char_ids officers officers_available coupon areas equipment_chest_count mood_raw trust_raw mood_percent trust_percent trust_level_name conversion_model category is_plated obtained_at char_id doc_count slot_name slot_label tactical_item active_effect passive_effect operator_detail operator_detail_id operator_fetched_at operator_stale'.split())
END_CHALLENGES = COMMON | frozenset('reports supported available kind stale records honors summary listed_count highest challenge_count start_at end_at stars weeks groups stages difficulty passed result first_pass_at'.split())
# Only panels a current command produces: stamina, calabash and the NTE record
# card remain because 我的总览 / 游戏 总览 still embed them.
PANEL_CAPS = {
 'nte':{'account':ACCOUNT,'stamina':STAMINA,'progress':PROGRESS,'exploration':EXPLORATION,'record':ACCOUNT|frozenset(('cards',)), 'roles':ROLE,'gacha':GACHA,'realestate':ASSETS,'vehicles':ASSETS,'teams':ASSETS},
 'wuthering_waves':{'account':ACCOUNT,'stamina':STAMINA,'progress':PROGRESS,'exploration':EXPLORATION,'roles':ROLE|frozenset(('extra',)),'gacha':GACHA,'combat':COMBAT,'calabash':CALABASH,'resources':RESOURCES},
 'endfield':{cap:END_REPORT for cap in ('account','exploration','roles','ship','honor','operator_detail')},
}
PANEL_CAPS['endfield']['gacha']=END_GACHA | frozenset('report four_star unknown_rarity history_total history_available history_limit history_truncated known_exact_intervals average_exact_pulls pool_label banners errors gifts unverified_records'.split())
PANEL_CAPS['endfield']['combat']=END_CHALLENGES
for _game in PANEL_CAPS:
 PANEL_CAPS[_game].update(events=CALENDAR,recent_events=CALENDAR)
DISPLAY_FIELDS = frozenset().union(COMMON,*[fields for caps in PANEL_CAPS.values() for fields in caps.values()])
PROVIDERS = frozenset(('kuro','tajiduo','skland','hypergryph','public'))
_TECHNICAL = re.compile(r'^(?:(?:缓存状态|快照状态|公共快照状态|完整性|来源诊断|来源状态|数据状态)(?:：|$)|缓存快照$|数据可能过期$|当前查询失败或待刷新，显示旧快照$|部分来源不可用，显示可用来源数据$)')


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


def user_notices(items):
    for item in items:
        if _TECHNICAL.match(str(item)):continue
        text=display_text(item).replace('；覆盖待核验。','。')
        if text.startswith('暂无成功快照；'):text='暂无可显示数据；请刷新后重试。'
        yield text


def panel_payload(game,provider,capability,payload):
    allowed=PANEL_CAPS.get(game,{}).get(capability)
    if allowed is None:raise RenderingUnavailable('qq_browser_unsupported_panel')
    if game=='endfield' and provider=='hypergryph' and capability=='account':allowed=ACCOUNT
    def visit(value,depth=0):
        if depth>14:raise RenderingUnavailable('qq_browser_data_limit')
        if isinstance(value,dict):
            out={}
            for key,child in value.items():
                if key not in allowed:continue
                if game=='endfield' and key in ('id','char_id','charId','operator_detail_id'):
                    out[key]=child if isinstance(child,str) and re.fullmatch(r'[A-Za-z0-9_-]{1,128}',child) else None
                elif key in ('sections','challenge_info') and isinstance(child,dict):
                    out[key]={f'bucket_{i}':visit(item,depth+1) for i,item in enumerate(child.values())}
                elif key=='by_level' and isinstance(child,dict):
                    out[key]={name:count for name,count in child.items() if name in ('轻波级','巨浪级','怒涛级','海啸级') and (count is None or type(count) in (int,float))}
                elif key in ('body','summary','content_text') and isinstance(child,str):
                    plain=re.sub(r'<(script|style|iframe)\b[^>]*>[\s\S]*?</\1>','',child,flags=re.I)
                    from html import unescape
                    out[key]=display_text(unescape(re.sub(r'<[^>]*>','',plain)))
                elif key in ('image_urls','images') and isinstance(child,list):out[key]=[url for item in child if (url:=safe_public_url(item))]
                elif key=='banner':out[key]=safe_public_url(child)
                elif key.endswith(('_url','_icon')) or key=='url':out[key]=safe_public_url(child)
                elif key in ('rarity_counts','phase_counts') and isinstance(child,dict):
                    choices=set('123456') if key=='rarity_counts' else set('0123456')
                    out[key]={str(k):v for k,v in child.items() if str(k) in choices and type(v) in (int,float) and v>=0}
                elif key in ('counts','rarity_distribution') and isinstance(child,dict):out[key]={str(k):v for k,v in child.items() if str(k) in ('3','4','5','6','S','A','B','unknown') and type(v) in (int,float)}
                else:out[key]=visit(child,depth+1)
            return out
        if isinstance(value,list):return [visit(item,depth+1) for item in value]
        if isinstance(value,str):return display_text(value)
        if value is None or type(value) in (bool,int,float):return value
        return None
    return visit(payload)


def game_panel(game,provider,capability,row,*,resolved=None):
    raw=row.payload
    if resolved is not None and capability=='roles':
        raw={**raw,'operators':[resolved]} if game=='endfield' and isinstance(raw,dict) else [resolved] if isinstance(raw,list) else {**raw,'entries':[resolved]}
    return {'game':game,'provider':provider,'capability':capability,'snapshot':metadata(row,panel_payload(game,provider,capability,raw))}


def game_snapshot(panels,now,page=1,*,title='游戏数据',command='总览',notices=()):
    games={panel['game'] for panel in panels}
    return snapshot('game_snapshot',next(iter(games)) if len(games)==1 else 'all',{'panels':panels,'notices':list(user_notices(notices))},now,page,title,command)


def notice_snapshot(card,now,page=1,*,command='帮助'):
    from .cards import validate_card_document
    card=validate_card_document(card)
    sections=[]
    for section in card['sections']:
        if _TECHNICAL.match(section['title']):continue
        items=[]
        for row in [section,*section.get('rows',[])]:
            if row is not section and row.get('title') and not _TECHNICAL.match(row['title']):items.append(display_text(row['title']))
            items.extend(display_text(field['label']+'：'+field['value']) for field in row.get('fields',[]) if not _TECHNICAL.match(field['label']))
        if items:sections.append({'title':display_text(section['title']),'items':items,**({'game':section['game']} if 'game' in section else {})})
    data={'title':display_text(card['title'],128),'sections':sections,'notices':list(user_notices(card['notices']))}
    return snapshot('notice',card['game'],data,now,page,data['title'],command)


def filtered_events_snapshot(snapshots,command,now,page=1):
    from .event_views import normalized,endpoint,recent_window,RECENT_HOURS
    panels=[]
    for game,row in snapshots.items():
        selected=[]
        for item in normalized(row.payload):
            first,last=endpoint(item,'start'),endpoint(item,'end')
            invalid=first is not None and last is not None and last<=first
            if command=='events':
                include=not invalid and first is not None and last is not None and first<=now<last
                include|=(invalid or first is None or last is None) and not (last and last<=now or first and first>now)
            else:
                sides,pending=recent_window(item,now)
                include=bool(sides) or pending
            if include:selected.append({**{key:value for key,value in item.items() if key!='display_title'},'name':item['display_title']})
        panels.append(game_panel(game,'public',command,replace(row,payload=selected)))
    return game_snapshot(panels,now,page,title='进行中的活动' if command=='events' else f'近期活动 · 未来 {RECENT_HOURS} 小时',command='活动' if command=='events' else '近期活动')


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
            if key in ('image_urls','images') and isinstance(child,list):
                out[key]=[url for item in child if (url:=safe_public_url(item))]
            elif key=='own_images' and isinstance(child,list):
                out[key]=[url for item in child if (url:=own_image(item))][:MAX_OWN_IMAGES]
            elif key=='banner':out[key]=safe_public_url(child)
            elif key.endswith(('_url','_icon')) or key=='icon_url':
                out[key]=safe_public_url(child)
            elif key=='version_metadata':out[key]=project(child,VERSION,depth=depth+1)
            elif key in ('rarity_distribution','counts') and isinstance(child,dict):
                out[key]={str(k):v for k,v in child.items() if str(k) in ('3','4','5','S','A','B','unknown') and type(v) in (int,float)}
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
        data=metadata(row,project(row.payload,CALENDAR_SHEET))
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


def role_snapshot(game,row,now,page=1,*,detail=None,resolved_id=None):
    if game=='nte':
        payload=project(row.payload,ROLE)
        if resolved_id:
            from ..character_search import character_id
            entries=payload.get('entries') if isinstance(payload,dict) else None
            selected=[entry for entry in entries or [] if isinstance(entry,dict) and character_id(entry)==resolved_id]
            if len(selected)!=1:raise RenderingUnavailable('qq_browser_selected_role_unavailable')
            payload={**payload,'entries':selected}
        elif isinstance(payload,dict) and isinstance(payload.get('entries'),list):
            payload={'schema_version':payload.get('schema_version'),
                'entries':[project(entry,NTE_OVERVIEW) for entry in payload['entries'] if isinstance(entry,dict)]}
        data=metadata(row,payload)
        data['display_mode']='detail' if resolved_id else 'roster'
        return snapshot('nte_role',game,{'snapshot':data},now,page,'异环 · 角色练度','异环 角色'+(' '+resolved_id if resolved_id else ''))
    if game=='wuthering_waves' and detail is not None:
        if not resolved_id:return None
        from ..wuwa_role_detail import role_detail_data
        data=role_detail_data(detail.payload,resolved_id,allow_flat_missing_identity=True)
        if data is None:return None
        return snapshot('wuwa_role',game,{'detail':project(data,ROLE),'fetched_at':detail.fetched_at},now,page,'鸣潮 · '+str(data.get('role',{}).get('role_name') or '角色详情'),'鸣潮 角色 '+resolved_id)
    return None


def gacha_snapshot(game,row,now,page=1,*,ledger=None):
    if game=='wuthering_waves':return snapshot('wuwa_gacha',game,{'archive':project(row.payload,GACHA)},now,page,'鸣潮 · 抽卡档案','鸣潮 抽卡')
    if game=='nte':return snapshot('nte_gacha',game,{'snapshot':metadata(row,project(row.payload,GACHA)),'ledger':project(ledger.payload,GACHA) if ledger is not None else None,'roles':[]},now,page,'异环 · 抽卡统计与账本','异环 抽卡')
    return None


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


def asset_requests(node, *, sheets=True):
    """Safe URL/mode pairs for mounted image fields and reviewed catalog fallbacks.

    Only the whitelisted display projection is inspected. Catalog matches use
    public entity names/IDs and the NTE frontend's reviewed name normalization,
    never account IDs, fuzzy titles or URL guesses.
    """
    if sheets and isinstance(node,dict) and node.get('kind') in SHEET_KINDS:
        # One request per address: the kinds of the redesigned page know what they show.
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
        return
    from .public_asset_catalog import CATALOG
    seen=set()
    portraits=set(CATALOG['games'].get('endfield',{}).get('portrait',{}).values())
    def emit(url,mode='icon'):
        safe=safe_public_url(url)
        if safe:
            if mode=='icon' and safe in portraits:mode='portrait'
            pair=(safe,mode)
            if pair not in seen:seen.add(pair);yield pair
    def catalogs(value,game,role_ids,include_portrait=False):
        if value.get('kind')=='current_count':return
        catalog=CATALOG['games'].get(game,{})
        names=[str(value[key]) for key in ('name','role_name','weapon_name','reward_name','char_name','id','role_id','char_id','charId','item_id','reward_id','resource_id')
               if type(value.get(key)) in (str,int)]
        for bucket,entries in catalog.items():
            if bucket=='skill' or bucket=='portrait' and not include_portrait:continue
            if game=='nte' and value.get('reward_type') and bucket in ('role','weapon'):
                reward_kind={'character':'role','arc':'weapon'}.get(value['reward_type']) if isinstance(value['reward_type'],str) else None
                if bucket!=reward_kind:continue
            if game=='wuthering_waves' and value.get('resource_type') in ('角色','武器') and bucket in ('role','weapon'):
                if bucket!={'角色':'role','武器':'weapon'}[value['resource_type']]:continue
            for name in names:
                url=entries.get(name)
                if not url and game=='nte' and bucket in ('role','weapon'):
                    normalized=re.sub(r'[·：:\s「」『』]','',name)
                    matches={image for label,image in entries.items() if re.sub(r'[·：:\s「」『』]','',label)==normalized}
                    if len(matches)==1:url=next(iter(matches))
                if url:yield from emit(url,'portrait' if bucket=='portrait' else 'icon')
        skill=catalog.get('skill',{})
        for role in role_ids:
            for name in names:
                url=skill.get(str(role)+'::'+name)
                if url:yield from emit(url)
    def visit(value,game='',mode='icon',role_ids=(),include_portrait=False):
        if isinstance(value,dict):
            if value.get('kind')=='nte_gacha':
                def pull_icons(child):
                    if isinstance(child,dict):
                        item=str(child.get('item_id',''))
                        # Same reviewed fallback used by officialPullIcon; newly
                        # released characters need not be in the static catalog.
                        if re.fullmatch(r'\d+',item):
                            yield from emit('https://webstatic.tajiduo.com/bbs/yh-game-records-web-source/character/tall/'+item+'.PNG')
                        elif re.fullmatch(r'fork_[a-zA-Z0-9_-]+',item):
                            yield from emit('https://webstatic.tajiduo.com/bbs/yh-game-records-web-source/character/fork/'+item+'.png')
                        for nested in child.values():yield from pull_icons(nested)
                    elif isinstance(child,list):
                        for nested in child:yield from pull_icons(nested)
                yield from pull_icons(value['display_data'])
            if value.get('kind')=='game_snapshot':
                for panel in value['display_data']['panels']:
                    cap=panel['capability'];payload=panel['snapshot']['payload'];current=panel['game']
                    if current=='endfield' and isinstance(payload,dict) and cap not in ('gacha','combat','news','events','recent_events'):
                        # A profile contains every report, and legacy copies of the
                        # same medal artwork. Request only the component's view;
                        # unused images must not evict visible icons from the LRU.
                        report=payload.get('report') or {}
                        training=report.get('training') or {}
                        operators=training.get('items',payload.get('operators',[]))
                        def roster(portraits=False):
                            for operator in operators if isinstance(operators,list) else []:
                                if isinstance(operator,dict):
                                    yield from visit({key:operator[key] for key in ('id','char_id','name','avatar_url','icon_url') if key in operator},current,include_portrait=portraits)
                        if cap in ('roles','training'):
                            # The roster image draws portrait role cards; icons stay first in the queue as their fallback.
                            yield from roster(True)
                        elif cap=='operator_detail':
                            yield from visit(payload.get('operator_detail'),current,include_portrait=True)
                        elif cap in ('honor','record'):
                            yield from visit(report.get('honor',payload.get('achievements')),current)
                        elif cap in ('regions','exploration'):
                            yield from visit(report.get('regions',payload.get('regions')),current)
                        elif cap=='ship':
                            yield from visit(report.get('ship',payload.get('ship')),current)
                            yield from roster()
                        else:
                            yield from visit(report.get('overview',{'base':payload.get('base')}),current)
                            if cap=='account' and training.get('items'):
                                yield from roster()
                    elif cap=='roles' and current=='nte':
                        entries=payload.get('entries',[]) if isinstance(payload,dict) else payload if isinstance(payload,list) else []
                        for entry in entries:
                            if isinstance(entry,dict):yield from visit({key:entry[key] for key in ('id','name','icon_url') if key in entry},current)
                    elif cap=='teams' and current=='nte' and isinstance(payload,dict):
                        # Same name de-duplication as imageTeams in nte-display.js. The
                        # public command has no owned roster, so nothing else is filtered.
                        names=set()
                        for entry in payload.get('entries',[]):
                            if not isinstance(entry,dict):continue
                            if isinstance(entry.get('name'),str) and entry['name']:
                                if entry['name'] in names:continue
                                names.add(entry['name'])
                            yield from visit({key:child for key,child in entry.items() if key!='image_urls'},current)
                            for url in entry.get('image_urls',[]):
                                if isinstance(url,str) and re.search(r'peidui|2team_rec',url,re.I):
                                    yield from emit(url,'artwork')
                    else:
                        yield from visit(payload,current,'artwork' if cap in ('news','events','recent_events') else 'icon')
                        if current=='nte' and cap in ('realestate','vehicles') and isinstance(payload,dict):
                            for entry in payload.get('entries',[]):
                                # The image leaves explicitly unowned entries out, so their artwork is not fetched.
                                if not isinstance(entry,dict) or entry.get('owned') is False:continue
                                entity=str(entry.get('id',''))
                                # Exact public path contracts shared with nte-artwork.js.
                                if cap=='realestate' and re.fullmatch(r'bigword_[a-z]+_\d+',entity):
                                    yield from emit('https://webstatic.tajiduo.com/bbs/yh-game-records-web-source/realestate/detail/'+entity+'.png')
                                elif cap=='vehicles' and re.fullmatch(r'vehicle\d{3}',entity):
                                    yield from emit('https://webstatic.tajiduo.com/bbs/yh-game-records-web-source/verhicle/wide/'+entity+'.png')
                                for resident in entry.get('resident_ids',[]):
                                    yield from catalogs({'id':resident},current,())
                return
            current=value.get('game') if value.get('game') in CATALOG['games'] else game
            if value.get('kind')=='nte_role':
                detail=value['display_data']['snapshot'].get('display_mode')=='detail'
                payload=value['display_data']['snapshot'].get('payload')
                for entry in payload.get('entries',[]) if isinstance(payload,dict) else []:
                    if isinstance(entry,dict):
                        selected=entry if detail else {key:entry[key] for key in ('id','name','icon_url') if key in entry}
                        ids=(str(entry['id']),) if type(entry.get('id')) in (str,int) else ()
                        # The role sheet shows the official half-length art large: artwork size, not the 192px icon.
                        if detail and isinstance(entry.get('icon_url'),str):yield from emit(entry['icon_url'],'artwork')
                        yield from visit(selected,'nte',role_ids=ids)
                return
            if value.get('kind')=='wuwa_role':
                role=(value['display_data'].get('detail') or {}).get('role')
                # The official cut-out art heads the role sheet (artwork size); the outfit icon remains its fallback.
                if isinstance(role,dict) and isinstance(role.get('role_pic_url'),str):yield from emit(role['role_pic_url'],'artwork')
            current_mode='artwork' if value.get('kind')=='calendar' else mode
            # Child equipment/skill IDs are not character IDs. The selected
            # NTE role establishes this context once at its entries boundary.
            ids=role_ids
            if current_mode!='artwork':yield from catalogs(value,current,ids,include_portrait)
            for key,child in value.items():
                if key=='own_images':continue
                yield from visit(child,current,'artwork' if key in ('cover_url','banner') else current_mode,ids,
                                 include_portrait=current=='endfield' and key=='operator_detail')
        elif isinstance(value,list):
            for child in value:yield from visit(child,game,mode,role_ids,include_portrait)
        elif isinstance(value,str):
            if game=='endfield' and mode=='icon' and safe_public_url(value) and urlsplit(value).hostname not in ('web.hycdn.cn','bbs.hycdn.cn'):return
            yield from emit(value,mode)
    # Small mounted icons come before optional full portraits in the bounded queue.
    yield from sorted(visit(node),key=lambda request:{'icon':0,'artwork':1,'portrait':2}[request[1]])


def asset_urls(node):
    # Compatibility for callers needing URLs; mode-aware production uses asset_requests.
    yield from dict.fromkeys(url for url,_ in asset_requests(node))
