"""Public guide catalogs plus a cache-only overlay of the shared guide checks; no account or upstream access."""
from datetime import date
from functools import lru_cache
import json
import re
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit
from ..guide_ocr import reviews
from ..guide_batch import endfield_sections
from . import render_snapshot as shared
from . import presentation as view
from . import tips
from .assets import safe_public_url

DRAFT_MARK='自动提炼·待校对'
WUWA_TITLES={'weapons':'武器推荐','teams':'配队推荐','echo_sets':'声骸配装','echo_stats':'声骸词条','skill_priority':'技能加点优先级'}
# The extractor keeps at most this many image references of a post.
WUWA_IMAGE_LIMIT=10
# Section → public icon buckets, as tokenizeGuide (wuwa-icons.js) matches them.
WUWA_ICON_BUCKETS={'weapons':('weapon',),'teams':('role',),'echo_sets':('set','echo'),'echo_stats':('stat',)}
WUWA_HINT_LIMIT=48
CACHE_ERRORS=(AttributeError,KeyError,TypeError,ValueError,sqlite3.Error)

@lru_cache(maxsize=1)
def catalog():
    return json.loads(Path(__file__).with_name('role_guides.json').read_text(encoding='utf-8'))


def source_name(url):
    return {'shouyou.3dmgame.com':'3DM 手游', 'www.xiaoheihe.cn':'小黑盒',
            'gachage.win':'Gachage', 'www.taptap.cn':'TapTap', 'nteguide.com':'NTE Guide'}.get(urlsplit(url).hostname, '社区原帖')


@lru_cache(maxsize=1)
def _extra_icons():
    return json.loads((Path(__file__).parents[1]/'guide_icons.json').read_text(encoding='utf8'))


@lru_cache(maxsize=1)
def endfield_catalog():
    from .public_asset_catalog import CATALOG
    roles = CATALOG['games']['endfield']['role']
    covers = _extra_icons()['endfield']
    rows = json.loads((Path(__file__).parents[1]/'endfield_guides.json').read_text(encoding='utf-8'))['guides']
    result = []
    for row in rows:
        sources = [dict(id='main', author=row['source'], title=row['name']+' · 培养参考',
                        version=None if row['version']=='未确认' else row['version'], url=row['url'])]
        if row.get('teamUrl') and row['teamUrl'] != row['url']:
            sources.append(dict(id='team', author=row.get('teamSource') or source_name(row['teamUrl']),
                                title='阵容参考', version=row.get('teamVersion'), url=row['teamUrl']))
        sections = [dict(key='advice', title='培养要点', text=row['advice'], sourceId='main')]
        if row['weapons']:
            sections.append(dict(key='weapons', title='武器推荐', text='、'.join(row['weapons']), sourceId='main'))
        if row['teams']:
            sections.append(dict(key='teams', title='配队推荐', text='；'.join(' + '.join(team) for team in row['teams']),
                                 sourceId=sources[-1]['id']))
        for sheet in reviews():
            if (sheet['game'], sheet['id'], sheet['name']) != ('endfield', row['id'], row['name']):
                continue
            sources.append(dict(id=sheet['post'], author=sheet['author'], title=sheet['title'],
                                version=sheet['version'], url=sheet['url']))
            for key, block in sheet['blocks'].items():
                if key != 'identity' and block['verified']:
                    sections.append(dict(key='sheet_'+key, title='一图流 · '+block['title'],
                                         text=block['summary'], sourceId=sheet['post'],
                                         locator=f"第 {block['page']} 页 · {sheet['author']} · " +
                                                 ('V'+sheet['version'] if sheet['version'] else '版本未确认')))
        extra_sources, extra_sections = endfield_sections(row)
        sources.extend(extra_sources)
        sections.extend(extra_sections)
        image = roles.get(row['name']) or safe_public_url(covers.get(row['name']))
        result.append({**row, 'game':'endfield', 'sections':sections, 'sources':sources,
                       **({'image':image, 'asset_hints':[image]} if image else {})})
    return result


def review_line(row, now, mark):
    if mark:
        return '自动提炼内容未经人工核对'
    stamp = row.get('checkedAt') or row.get('reviewed_at') or row.get('partial_reviewed_at')
    if not stamp and row.get('game') == 'wuthering_waves':
        stamp = row.get('reviewedAt') or '2026-09-25'
    label = '部分核查' if row.get('partial_reviewed_at') and not row.get('reviewed_at') else '内容核查'
    try:
        age = (now.astimezone(view.BEIJING).date() - date.fromisoformat(stamp[:10])).days
    except (TypeError, ValueError):
        return '核查日期未确认'
    update = '来源更新 '+row['updatedAt']+' · ' if row.get('updatedAt') else ''
    return update+label+' '+stamp[:10]+(' · 已满 90 天，待复核' if age >= 90 else '')


# What a picture writes of one subject: its key, its title for each game, and the sections that speak of it.
# The text of a one-picture guide comes first, then what the other sources add.
BLOCKS=(('teams',('配队','配队','配队'),('sheet_teams','teams')),('weapons',('武器','弧盘','武器'),('sheet_weapons','weapons')),
        ('sets',('声骸','卡带','装备'),('echo_sets','sets','sheet_sets','sheet_stats','gear')),('stats',('声骸词条','卡带词条','词条'),('echo_stats','stats')),
        ('skills',('技能加点',)*3,('skill_priority','skills','sheet_skills')),('advice',('培养要点',)*3,('advice',)))
# Titles this program gave a source that has none of its own.
OWN_TITLES=('培养参考','阵容参考','补充资料','弧盘补充资料')


def _gear(text):
    return [re.sub(r'^(?:M\.I\.|50式)|·[壹贰叁叄肆]型$','',name.removesuffix('两件')) for name in re.split('[、，]',text.removeprefix('可尝试搭配').rstrip('。'))]


def blocks(guide):
    """The sections of a guide by subject, so that several sources of one subject stand together."""
    found={}
    for section in guide['sections']:found.setdefault(section.get('key'),[]).append(section)
    text=lambda key:'\n'.join(part['text'].strip() for part in found.get(key,[]) if part.get('text','').strip())
    if guide.get('game')=='endfield' and text('advice').startswith('可尝试搭配'):
        # The same pieces with their full names; said once when the other source already names them.
        gear=found.pop('advice')
        if not all(name in text('sheet_sets') for name in _gear(gear[0]['text'])):found['gear']=gear
    index=['wuthering_waves','nte','endfield'].index(guide.get('game'))
    result=[];used=set()
    for key,titles,sources in BLOCKS:
        own=[source for source in sources if source in found]
        used.update(own)
        if not own:continue
        parts=[];also=[];listed=[]
        for source in own:
            words=text(source)
            if not words:continue
            if source=='teams' and 'sheet_teams' in own and text('sheet_teams'):words='其他组合：'+words
            if source=='weapons' and 'sheet_weapons' in own and text('sheet_weapons'):
                listed=words.split('、')
                rest=[name for name in words.split('、') if name not in text('sheet_weapons')]
                # The picture shows these by their icon.
                also.extend(rest)
                continue
            parts.append(words)
            parts.extend('（'+note+'）' for part in found[source] if (note:=part.get('note') or '') and '待核' in note and '自动提炼' not in note)
        result.append({'key':key,'title':titles[index],'parts':list(dict.fromkeys(parts)),'also':also,'listed':listed})
    result.extend({'key':'other','title':section['title'],'parts':[section['text']],'also':[],'listed':[]} for key,sections in found.items() if key not in used for section in sections if section.get('text','').strip())
    return result


def _day(stamp):
    found=re.match(r'(\d{4})-(\d\d)-(\d\d)',stamp or '')
    return f'{found[1]}年{int(found[2])}月{int(found[3])}日' if found else ''


def credit(guide,review):
    """(who wrote it and for which version, when it was checked); no address."""
    def version(source):
        # 1.7（作者暂标） is 1.7 版本（作者暂标）.
        number,mark,rest=(source.get('version') or '').lstrip('vV').partition('（')
        return f'{number} 版本{mark}{rest}' if number else '版本未确认'
    versions=[version(source) for source in guide['sources']];same=len(set(versions))==1
    titles={}
    for source,own in zip(guide['sources'],versions):
        title=source.get('title') or '';author=(source.get('author') or '社区').replace(' · ',' ')
        named=titles.setdefault((author,own),[])
        if title and title.split(' · ')[-1] not in OWN_TITLES and title not in named:named.append(title)
    names=[author+''.join(f'《{title}》' for title in found)+('' if same else ' '+own) for (author,own),found in titles.items()]
    sources='来源：'+'；'.join(names)+(f'，{versions[0]}' if same else '')+'。' if names else ''
    checked=re.search(r'(内容核查|部分核查) (\S+)',review)
    if checked:return sources,_day(checked[2])+(' 核对' if checked[1]=='内容核查' else ' 核对了一部分')+('，已满 90 天，可能过时。' if '已满 90 天' in review else '。')
    return sources,'' if '自动提炼' in review else '没有核对日期。'


def _source_lines(sources):
    """The sources in lines of at most 170 characters, as a text notice allows."""
    lines=['']
    for part in re.split('(?<=；)',sources):
        for at in range(0,len(part),170):
            piece=part[at:at+170]
            if len(lines[-1])+len(piece)>170:lines.append('')
            lines[-1]+=piece
    return [line for line in lines if line]


def warnings(guide,gap):
    """What a reader has to know before following it."""
    freshness=guide.get('freshness') or {};lines=[]
    if freshness.get('mark'):lines.append('自动提炼的内容，还没有人核对过')
    lines.extend(line.replace('可在网站查看原帖。','').replace('，待核查','，还没有核对').replace('，摘要待复核','，这里的内容还没有跟着改') for line in freshness.get('lines',[]) if '待核查' in line or '待复核' in line)
    if guide['missing']:lines.append('还没有整理出文字：'+'、'.join(guide['missing']) if guide['blocks'] else '还没有整理出文字，可以到网站看原图')
    if gap:lines.append(gap.rstrip('。'))
    return lines


def _facts(guide):
    """Element, weapon or class, and rarity, as far as they are published."""
    from game_assistant.web_art import MANIFEST
    name=guide['name']
    if guide['game']=='endfield':
        facts=MANIFEST['endfield']['roles'].get(name,{}).get('facts')
        return [facts[0],facts[1],{4:'四星',5:'五星',6:'六星'}[facts[2]]] if facts else []
    return [value for value in (guide.get('attribute') or guide.get('element'),WUWA_WEAPONS.get(name) if guide['game']=='wuthering_waves' else guide.get('role')) if value]


WUWA_WEAPONS={name:kind for kind,names in {
    '迅刀':'散华 绯雪 长离 爱弥斯 秧秧 卡提希娅 仇远 丹瑾 椿 布兰特 秧秧·玄翎 漂泊者','长刃':'露帕 莫宁 卡卡罗 今汐 奥古斯塔 忌炎 清宵 灯灯 千咲 桃祈','佩枪':'珂莱塔 穗穗 炽霞 莫特斐 丽贝卡 秋水 夏空 琳奈 露西 嘉贝莉娜',
    '臂铠':'凌阳 釉瑚 渊武 相里要 鉴心 尤诺 赞妮 陆·赫斯 西格莉卡 洛可可','音感仪':'白芷 折枝 洛瑟菈 安可 达妮娅 吟霖 卜灵 心 维里奈 守岸人 菲比 坎特蕾拉 弗洛洛'}.items() for name in names.split()}


def _named(guide):
    """Pictures of the operators and weapons that the text of a 终末地 guide names."""
    from .public_asset_catalog import CATALOG
    icons=CATALOG['games']['endfield'];found={}
    text='\n'.join(section.get('text') or '' for section in guide['sections'] if section.get('key') in ('teams','sheet_teams','weapons','sheet_weapons'))
    for bucket in ('role','weapon'):
        found.update({name:url for name,url in icons[bucket].items() if len(name)>1 and not name.isascii() and name in text})
        found.update({name:url for name,url in icons[bucket].items() if len(name)==1 and re.search(rf'(?<![\u4e00-\u9fff]){name}(?![\u4e00-\u9fff])',text)})
    return found


def _picture(guide,review,gap):
    """Add what the picture shows beside the sections themselves."""
    from .role_sheet import art_name
    form=guide.get('attribute') if guide['name']=='漂泊者' else ''
    found=blocks(guide)
    guide['blocks']=[block for block in found if block['parts']]
    guide['missing']=[block['title'] for block in found if not block['parts']]
    guide['credit']=''.join(credit(guide,review))
    guide['notices']=warnings(guide,gap)
    guide['facts']=_facts(guide)
    guide['command']=guide['name']+(f'·{form}' if form else '')
    guide['art']=art_name(guide['game'],guide['name'],guide.get('id'))
    if guide['game']=='endfield':
        guide['asset_hints']=list(dict.fromkeys((*guide['asset_hints'],*_named(guide).values())))


def picture_requests(guide):
    """(address, cache mode) for the picture: the icons its words name, and the portrait when there is no larger art."""
    if guide.get('image') and safe_public_url(guide['image']):yield guide['image'],'event'
    for url in guide['asset_hints']:
        if url!=guide.get('image'):yield url,'icon'


def _matches(rows,name):
    found=[]
    for g in rows:
        element = g.get('attribute') or g.get('element') or ''
        form = g['name']+'·'+element
        names = [g['name'], form, *g.get('aliases',[])]
        if g['name']=='漂泊者':
            names.extend((element+g['name'], form+'·'+g['id']))
        if name in names:
            found.append(g)
    # Both genders use the same build for a given Rover element.
    if len(found)>1 and all(g['name']=='漂泊者' for g in found):
        forms = {g.get('attribute'):g for g in found}
        found = list(forms.values())
    return found


def guide_name(game,entry,sources=None):
    """The word to send for this character's guide, '' when there is none to show."""
    from .role_sheet import form_of
    name=str(entry.get('name') or '');form=form_of(game,entry)
    rows=endfield_catalog() if game=='endfield' else catalog()['guides'].get(game,[])
    for word in dict.fromkeys((name+'·'+form if form else name,name)):
        if word and len(_matches(rows,word))==1:return word
    if name and sources is not None and (_draft(name,sources) if game=='wuthering_waves' else sources.discovered(name) if game=='nte' else None):return name
    return ''


def recommendation(fit,game):
    if not fit:
        return ''
    parts = []
    if fit.get('team'):
        parts.append('你能组这一队：'+' + '.join(fit['team']))
    if fit.get('weapon'):
        parts.append('你已经装着推荐的'+('弧盘' if game=='nte' else '武器')+'：'+fit['weapon'])
    return '；'.join(parts)

class GuideSources:
    """The shared guide services, read only through their synchronous cache methods.

    Live state is read on every reply (never cached here); a missing service or
    contract method keeps the static catalog reply unchanged.
    """
    def __init__(self,wuwa=None,nte=None):
        self.wuwa,self.nte=wuwa,nte

    def wuwa_state(self,character_id):
        reader=getattr(self.wuwa,'cached_by_id',None)
        if reader is None:return None
        try:value=reader(str(character_id))
        except CACHE_ERRORS:return None
        return value if isinstance(value,dict) else None

    def nte_state(self,post_id):
        reader=getattr(self.nte,'status',None)
        if reader is None or type(post_id) is not int:return None
        try:
            status=reader(post_id)
            if not isinstance(status,dict):return None
            cached=self.nte.cached(post_id) if hasattr(self.nte,'cached') else None
        except CACHE_ERRORS:return None
        images=cached.get('images') if isinstance(cached,dict) else None
        return {**status,'image_count':len(images) if isinstance(images,list) else None}

    def nte_post(self, names):
        try:
            return next((post for post in self.nte.new_posts() if post.get('role') in names), None)
        except CACHE_ERRORS:
            return None

    def discovered(self, name):
        from game_assistant.nte_guides_catalog import guide_catalog
        try:
            post = self.nte_post([name])
            if not post or shared.display_text(name) != name:
                return None
            catalog = guide_catalog([post])
            row = next((g for g in catalog['guides'] if g.get('discovered') and g['name']==name), None)
            if not row:
                return None
            sections = [{**s, 'sourceId':'supplement' if row.get('supplement_url') and s.get('items') else row['source_id'],
                         'text':'\n'.join(s.get('items') or [])}
                        for s in row['sections']]
            sources = [s for s in catalog['sources'] if s['id']==row['source_id']]
            if row.get('supplement_url'):
                sources.append(dict(id='supplement',title='补充资料',author=source_name(row['supplement_url']),
                                    version=None,url=row['supplement_url']))
            if row.get('weapon_url'):
                sources.append(dict(id='disc',title='弧盘补充资料',author=source_name(row['weapon_url']),
                                    version=None,url=row['weapon_url']))
                for section in sections:
                    if section['key']=='weapons':
                        section['sourceId']='disc'
            return {**row, 'game':'nte', 'sections':sections, 'sources':sources}
        except CACHE_ERRORS:
            return None

    def candidates(self, game):
        try:
            runner=self.wuwa.runner
            result=runner.wuwa_candidates() if game=='wuthering_waves' else runner.endfield_candidates()
            return [p['name'] for p in result['new_posts'] if isinstance(p.get('name'),str)]
        except CACHE_ERRORS:
            return []

def _pending(character_id,state):
    from game_assistant.guide_jobs import pending_candidate
    candidates=state.get('candidates')
    return pending_candidate(character_id,{**state,'candidates':[c for c in candidates if isinstance(c,dict)] if isinstance(candidates,list) else []})

def _roster():
    from game_assistant.guide_jobs import guide_roster
    return guide_roster()

def _guide(row):
    fields=('id','name','game','attribute','element','role','status','image','aliases')
    guide={key:row[key] for key in fields if key in row}
    guide['asset_hints']=[url for url in row.get('asset_hints',[]) if safe_public_url(url)]
    # A missing version stays null: str(None) printed "VNone" in the image.
    guide['sources']=[{key:(str(source[key]) if key=='id' else None if source[key] is None else shared.display_text(source[key])) for key in ('id','title','author','version','url') if key in source} for source in row.get('sources',[])]
    guide['sections']=[{key:(str(section[key]) if key=='sourceId' else shared.display_text(section[key])) for key in ('key','title','text','note','sourceId') if key in section} for section in row.get('sections',[])]
    for part, section in zip(guide['sections'], row.get('sections', [])):
        locator = section.get('locator')
        pages = section.get('pages')
        if pages and part.get('sourceId') not in ('disc', 'supplement'):
            locator = '原帖第 ' + '、'.join(str(n) for n in pages) + ' 页'
        if guide.get('game')=='wuthering_waves' and len(guide['sources'])>1:
            source = next((s for s in guide['sources'] if s['id']==part.get('sourceId')), {})
            version = source.get('version')
            locator = ' · '.join(filter(None, (locator, source.get('author'), 'V'+version if version else '版本未确认')))
        if locator:
            part['note'] = ' · '.join(filter(None, (shared.display_text(locator), part.get('note'))))
    return guide


def _live_row(base,live):
    """A stored extraction projected onto the static entry shape (titles as the website names them)."""
    titles={s.get('key'):s.get('title') for s in base.get('sections',[])}
    sections=[{key:s[key] for key in ('key','text','note','sourceId','locator') if isinstance(s.get(key),str)}|{'title':titles.get(s.get('key')) or WUWA_TITLES.get(s.get('key'),'培养建议')}
              for s in live['sections'] if isinstance(s,dict)]
    sources=[{key:s.get(key) for key in ('id','title','author','version','url')} for s in live['sources'] if isinstance(s,dict)]
    return {**base,'sources':sources,'sections':sections}

def _reviewed(live):
    return isinstance(live,dict) and isinstance(live.get('sections'),list) and len(live['sections'])==5 and all(isinstance(s,dict) and s.get('status')=='reviewed' for s in live['sections'])

def _usable(live,character_id):
    return isinstance(live,dict) and str(live.get('id'))==str(character_id) and isinstance(live.get('sections'),list) and isinstance(live.get('sources'),list)

def _checked(value):
    text=view.format_time(value)
    return None if text=='未知' else text

def _wuwa_hints(guide):
    """Icon URLs the page's tokenizer can show for live text: a superset by name, never by position.

    Static entries carry hints exported with the catalog; live extractions get them here from the
    public icon catalog and the exported aliases, so their QQ image matches the website.
    """
    from .public_asset_catalog import CATALOG
    icons=CATALOG['games']['wuthering_waves'];aliases=(catalog().get('wuwa_guide_aliases') or {}).get('sections',{})
    urls=[guide.get('image')]
    for section in guide['sections']:
        key,text=section.get('key'),section.get('text') or ''
        if key=='skill_priority':
            prefix=str(guide['id'])+'::'
            urls+=[url for name,url in icons.get('skill',{}).items() if name.startswith(prefix)]
            urls.extend(_extra_icons()['skills'].get(str(guide['id']),{}).values())
            wiki = _extra_icons()['wikiSkills'].get(str(guide['id']), {})
            for group in wiki.get('skills', {}).values():
                urls.extend(item['icon'] for item in group if safe_public_url(item['icon']))
            continue
        for bucket in WUWA_ICON_BUCKETS.get(key,()):
            entries=icons.get(bucket,{})
            urls+=[url for name,url in entries.items() if not name.isdigit() and name in text]
            urls+=[entries[name] for alias,name in (aliases.get(key) or {}).items() if alias in text and name in entries]
    return [url for url in dict.fromkeys(urls) if url and safe_public_url(url)][:WUWA_HINT_LIMIT]

def _can_replace(row, live):
    def version(source):
        parts = str(source.get('version')).split('.')
        return tuple(map(int, parts)) if all(p.isdecimal() for p in parts) else ()
    baseline = max(map(version, row['sources']), default=())
    return bool(live['sources']) and all(isinstance(s,dict) and version(s)>=baseline for s in live['sources'])


def _wuwa_overlay(row,state,*,draft):
    """Static base (or the live draft) plus the freshness lines of one cached check."""
    live=state.get('active_guide')
    shown=row
    if draft:shown=_live_row(row,live)
    elif _usable(live,row['id']) and _reviewed(live) and _can_replace(row,live):
        # Same replacement rule as the website: only a fully reviewed extraction replaces the catalog.
        shown=_live_row(row,live)
    guide=_guide(shown)
    if shown is not row:
        from .public_asset_catalog import CATALOG
        roles=CATALOG['games']['wuthering_waves'].get('role',{})
        guide['image']=row.get('image') or roles.get(str(row['id'])) or roles.get(row['name'])
        if not guide['image']:guide.pop('image')
        guide['asset_hints']=_wuwa_hints(guide)
    checked=_checked(state.get('checked_at'))
    lines=[]
    # A preferred post newer than the shown guide stays 待核查 until reviewed (same rule as the admin card).
    if _pending(row['id'],state):
        lines.append('库街区有新攻略帖，待核查'+('（检查于 '+checked+'）' if checked else ''))
    elif checked:lines.append('攻略检查于 '+checked)
    images=live.get('images') if shown is not row and isinstance(live,dict) else None
    if isinstance(images,list) and images:
        count=len(images)
        lines.append(('原帖共 %d 张图' if count<WUWA_IMAGE_LIMIT else '原帖至少 %d 张图')%count+'，可在网站攻略页「查看原帖」查看')
    return guide,lines

def _nte_overlay(row,state):
    guide=_guide(row);lines=[]
    if state.get('summary_changed') is True:lines.append('原帖有更新，摘要待复核')
    checked=_checked(state.get('fetched_at'))
    if checked:lines.append('攻略检查于 '+checked)
    if state.get('image_count'):lines.append('原帖共 %d 张图，可在网站「原图与来源」查看'%state['image_count'])
    return guide,lines

def _draft(name,sources):
    """A WuWa role without a static entry: its stored extraction, resolved by name through the roster."""
    if sources is None:return None
    matches=[r for r in _roster() if r.get('static') is False and name in (r.get('name'),str(r.get('name'))+'·'+str(r.get('attribute') or ''))]
    if len(matches)!=1:return None
    role=matches[0];state=sources.wuwa_state(role.get('character_id'))
    if state is None or not _usable(state.get('active_guide'),role.get('character_id')):return None
    base={'id':str(role['character_id']),'name':str(role['name']),'game':'wuthering_waves','attribute':str(role.get('attribute') or '')}
    return (*_wuwa_overlay(base,state,draft=True),state['active_guide'])

def reply(game,name,now,page=1,sources=None,match=None):
    """(card, snapshot); a notice has no snapshot of its own."""
    command=(view.GAME_NAMES[game]+' ' if game else '')+'攻略'+(' '+name if name else '')
    rows=[g for current,items in catalog()['guides'].items() if game is None or current==game for g in items]
    if game=='endfield':
        rows=endfield_catalog()
    title=(view.GAME_NAMES[game]+' ' if game else '')+'角色攻略'
    if name is not None:
        found=_matches(rows,name)
        if not found and game=='nte' and sources and (candidate:=sources.discovered(name)):
            found=[candidate]
        overlay=mark=post=live=None
        if len(found)==1:
            row=found[0]
            if sources is not None and row.get('game')=='wuthering_waves':
                state=sources.wuwa_state(row['id'])
                overlay=_wuwa_overlay(row,state,draft=False) if state is not None else None
                live=state.get('active_guide') if state else None
            elif sources is not None and row.get('game')=='nte':
                post=sources.nte_post([row['name'], *row.get('aliases',[])])
                state=sources.nte_state(row.get('source_id'))
                overlay=_nte_overlay(row,state) if state is not None else None
            guide,lines=overlay or (_guide(row),[])
            if post and not row.get('discovered') and post.get('id',0) > row.get('source_id',0):
                lines.append('塔吉多发现新攻略，待核查。可在网站查看原帖。')
        elif not found and game=='wuthering_waves':
            overlay=_draft(name,sources)
            # A fully reviewed extraction (e.g. a registered fingerprint) is not a draft.
            if overlay:guide,lines,live=overlay;mark=None if _reviewed(live) else DRAFT_MARK
        if len(found)==1 or overlay:
            base = _guide(found[0]) if found else {}
            static = guide['sections'] == base.get('sections') and guide['sources'] == base.get('sources')
            reviewed_row = found[0] if static else {}
            if not static and _reviewed(live):
                from game_assistant.wuwa_reviewed_guides import REVIEWED
                entry = REVIEWED.get(str(live.get('sourceId')))
                if entry and entry['character_id']==str(guide['id']) and entry['fingerprint']==live.get('fingerprint'):
                    reviewed_row = {**guide, 'reviewedAt':entry['reviewedAt']}
            review = review_line(reviewed_row,now,mark)
            if static and found[0].get('gap_note'):
                review += ' · '+view.text(found[0]['gap_note'],95)
            elif not any(s.get('text') for s in guide['sections']):
                review += ' · 文字摘要待补全，请查看原图'
            missing = [part['title'] for part in guide['sections'] if not part.get('text','').strip()]
            if missing:
                review += ' · 待核验：' + '、'.join(missing)
            if game=='nte' and guide['sources'] and found and found[0].get('image_review'):
                lines.append('网站 → 异环 → 攻略 → '+guide['name']+' → 原图与来源')
            elif game=='endfield' and any(p['key'].startswith('sheet_') for p in guide['sections']):
                lines.append('网站 → 终末地 → 全员练度 → '+guide['name']+' → 查看攻略 → 一图流')
            elif game=='wuthering_waves' and any('原帖第 ' in p.get('note','') for p in guide['sections']):
                lines.append('网站 → 鸣潮 → 公开角色攻略 → '+guide['name']+' → 查看原帖')
            if lines or mark:
                guide['freshness']={'mark':mark,'lines':lines[:4]}
            guide['review'] = view.text(review, 170)
            reviewed = reviewed_row and (reviewed_row.get('status')!='original_only' or reviewed_row.get('partial_reviewed_at'))
            suggestion = recommendation(match(reviewed_row),game) if reviewed and match and not mark else ''
            if suggestion:
                guide['suggestion'] = suggestion
            _picture(guide,review,(found[0].get('gap_note') or '')[:95] if static else '')
            sources_line,checked_line=credit(guide,review)
            heading=view.GAME_NAMES[game]+' '+guide['command'].replace('·',' ')+' 攻略'
            # A field holds at most 180 characters; longer words go on in the next one.
            sections = [{'title':block['title'],'fields':[{'label':'建议' if len(pieces)==1 else str(index),'value':piece} for index,piece in enumerate(pieces,1)]}
                        for block in guide['blocks'] for parts in [block['parts']+(['也可以用：'+'、'.join(block['also'])] if block['also'] else [])] for pieces in [[part[at:at+170] for part in parts for at in range(0,len(part),170)]]]
            card=view.document('detail',game,heading,sections=sections,
                               subtitle=suggestion, footer=checked_line, notices=[*guide['notices'][:4],*_source_lines(sources_line)][:6])
            return card,shared.snapshot('guide',game,{'guide':guide},now,page,heading,command)
        known=view.GAME_NAMES.get(game,'鸣潮')
        if len(found)>1:
            card=tips.tip(game,'有多种形态',f'{name}的几种形态攻略不同',look='role',
                          lines=[(f"{known} 攻略 {g['name']}·{g.get('attribute') or g.get('element') or ''}",'这种形态的攻略') for g in found])
            return card,None
        waiting=game in ('wuthering_waves','endfield') and sources and name in sources.candidates(game) or game=='nte' and sources and sources.nte_post([name])
        short=name if len(name)<=6 else '这个角色'
        reason='来源有新攻略，内容还没有核对' if waiting else '还没有收录核对过的内容'
        lines=[('网站','到网站上看来源'),(f'{known} 角色','自己的全部角色'),('帮助','全部指令')]
        card=tips.tip(game,f'没有{short}的攻略',reason,look='role',lines=lines,footer='B 站可以搜猫冬MT“终末地攻略合集”，或靡弦“全角色一图流”。' if game=='endfield' and not waiting else '')
        return card,None
    # No index image: a bare 攻略 points to the named form.
    example={'wuthering_waves':'鸣潮 今汐 攻略','nte':'异环 娜娜莉 攻略','endfield':'终末地 伊冯 攻略'}
    lines=[(line,'换成要查的角色名') for key,line in example.items() if game in (None,key)]
    waiting=len(sources.candidates(game)) if game in ('wuthering_waves','endfield') and sources else 0
    card=tips.tip(game,'要写角色名',f'已收录 {len(rows)} 名角色的攻略',look='role',lines=lines,footer=f'另有 {waiting} 篇新攻略还没有核对。' if waiting else '')
    return card,None
