"""Explicit cached payload projections into the common display-only card model.

Only named, existing source fields cross this boundary. Missing values remain
unknown; role caches represent observed equipment, never complete inventories.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import math
import re

from .cards import validate_card_document
from .commands import GAME_NAMES, safe_text

BEIJING = timezone(timedelta(hours=8))
PRIVATE_LABELS = re.compile(r'score|rank|rating|token|secret|password|credential|authorization|uid|评分|评级|排名|伤害估算|凭据|密码|令牌',re.I)
LABELS = {'account':'账号', 'stamina':'体力', 'roles':'角色', 'exploration':'探索',
          'combat':'挑战', 'progress':'进度', 'gacha':'抽卡', 'record':'档案', 'events':'活动', 'news':'公告',
          'calabash':'数据坞','activities':'活动进度','resources':'资源','realestate':'房产','vehicles':'车辆','teams':'队伍'}
PROVIDERS = {'hypergryph':'鹰角寻访', 'skland':'森空岛档案'}


def text(value, limit=72):
    if value is None or not isinstance(value, (str, int, float, bool)):
        return '未知'
    if isinstance(value, float) and not math.isfinite(value):
        return '未知'
    if type(value) is bool:
        value = '是' if value else '否'
    clean = safe_text(str(value)).replace('\n', ' ').strip() or '未知'
    return clean if len(clean)<=limit else clean[:limit-1]+'…'


def field(label, value):
    output={'label': text(label, 32), 'value': text(value)}
    if type(value) in (int,float) and math.isfinite(value) and 0<=value<=10**12:
        output['metric']={'current':value,'maximum':None}
    return output


def format_time(value):
    """Explicit time fields only: ISO/epoch -> Beijing minutes; absence stays unknown."""
    if isinstance(value,bool) or value is None:return '未知'
    try:
        if isinstance(value,(int,float)):
            if not math.isfinite(value) or value<=0:return '未知'
            moment=datetime.fromtimestamp(value/1000 if value>=10**11 else value,timezone.utc)
        elif isinstance(value,datetime):moment=value
        elif isinstance(value,str):
            if re.fullmatch(r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}',value):
                moment=datetime.strptime(value,'%Y-%m-%d %H:%M').replace(tzinfo=BEIJING)
            else:
                if not re.search(r'[T ]\d{2}:\d{2}',value):return '未知'
                moment=datetime.fromisoformat(value.replace('Z','+00:00'))
        else:return '未知'
        if moment.tzinfo is None:moment=moment.replace(tzinfo=timezone.utc)
        return moment.astimezone(BEIJING).strftime('%Y-%m-%d %H:%M')
    except (ValueError,TypeError,OverflowError,OSError):return '未知'


def time_field(label,value):
    return field(label,format_time(value))


def number(value):
    return value if type(value) in (int,float) and math.isfinite(value) and 0<=value<=10**12 else None


def metric_field(label,current,maximum):
    output=field(label,pair(current,maximum))
    output['metric']={'current':number(current),'maximum':number(maximum)}
    return output


def image_ref(cache,game,kind,identifier=None,url=None):
    if cache is None:return None
    if url:
        ref=cache.register_url(url)
        if ref:return ref
    return cache.ref_for(game,kind,identifier) if identifier is not None else None


def with_image(target,ref):
    if ref:target['image']=ref
    return target


def pair(current, maximum):
    return text(current)+'/'+text(maximum)


def obj(value):
    return value if isinstance(value, dict) else {}


def rows(value):
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def label(game, provider=''):
    return GAME_NAMES[game]+(' · '+PROVIDERS[provider] if provider in PROVIDERS else '')


def metadata(snapshot):
    if snapshot.payload is None:
        state = '暂无成功快照；请发送「刷新 游戏」或在网站采集'
    elif snapshot.state not in ('ok', 'success'):
        sources = getattr(snapshot, 'poll_status', {}).get('source_statuses', {})
        state = ('部分来源不可用，显示可用来源数据' if getattr(snapshot, 'stale', None) is False
                 and any(obj(s).get('state') in ('error', 'auth_expired') for s in sources.values())
                 else '当前查询失败或待刷新，显示旧快照')
    elif getattr(snapshot, 'stale', False):
        state = '数据可能过期'
    else:
        state = '缓存快照'
    complete = '不完整' if snapshot.complete is False else '完整' if snapshot.complete is True else '未知'
    return [field('数据状态', state), time_field('更新时间', snapshot.fetched_at), field('完整性', complete)]


def document(kind, game, title, *, sections=None, notices=None, footer='', subtitle=''):
    return dict(version=3, kind=kind, game=game or 'all', title=text(title, 90), subtitle=text(subtitle, 170) if subtitle else '',
                sections=sections or [], notices=notices or [], footer=text(footer,170) if footer else '')


def help_document():
    """Every line comes from the command registry, so help matches the parser."""
    from .commands import REGISTRY
    grouped={}
    for entry in REGISTRY:
        if entry.section:grouped.setdefault(entry.section,[]).append(field(entry.syntax,entry.description))
    return document('help','all','指令',subtitle='群里要先 @ 机器人',sections=[{'title':title,'layout':'help','fields':fields} for title,fields in grouped.items()],
        notices=['[ ] 里的字可以换，发送时不带括号。游戏填鸣潮、异环、终末地，角色填全名。','每个群要单独绑定一次。群里查到的内容，群成员都能看到。'])


def role_entries(game, payload, provider=''):
    if game=='nte':return rows(obj(payload).get('entries'))
    if game=='endfield':return rows(obj(payload).get('operators')) if provider=='skland' else []
    return rows(payload) if isinstance(payload,list) else rows(obj(payload).get('roles'))


def role_sections(game, entry, asset_cache=None):
    common=[field('等级',entry.get('level'))]
    mappings = {
        'wuthering_waves': [('attribute','属性'),('chain','共鸣链'),('breach','突破'),('star_level','稀有度'),('weapon','武器类型')],
        'nte': [('quality','稀有度'),('element','属性'),('awaken_level','觉醒'),('mix_level','共鸣'),('affinity_exp','好感')],
        'endfield': [('rarity','稀有度'),('potential','潜能'),('evolve_phase','精英化'),('profession','职业'),('property','属性')],
    }
    for key,title in mappings[game]:
        common.append(field(title,entry.get(key)))
    sections=[with_image({'title':'角色资料','layout':'detail', 'fields':common},image_ref(asset_cache,game,'role',entry.get('id') or entry.get('role_id') or entry.get('name'),entry.get('icon_url') or entry.get('avatar_url')))]
    weapon=obj(entry.get('weapon'))
    if weapon:
        fields=[field('名称',weapon.get('name')),field('等级',weapon.get('level'))]
        for key,title in (('mix_level','叠加'),('refine_level','精炼'),('breakthrough_level','突破')):
            if key in weapon:fields.append(field(title,weapon[key]))
        sections.append(with_image({'title':'当前装备 · 武器','layout':'equipment', 'fields':fields},image_ref(asset_cache,game,'weapon',weapon.get('name'),weapon.get('icon_url'))))
    equipment=rows(entry.get('equipment'))
    if equipment:
        sections.append({'title':'当前装备 · 护具','layout':'equipment', 'rows':[with_image({'title':text(item.get('name')), 'subtitle':text(item.get('slot')),
             'fields':[field('等级',item.get('level'))]},image_ref(asset_cache,game,'equipment',item.get('name'),item.get('icon_url'))) for item in equipment]})
    for key,title in (('skills','技能'),('city_skills','都市技能')):
        found=rows(entry.get(key))
        if found:sections.append({'title':title,'layout':'skills','rows':[with_image({'title':text(item.get('name')),'fields':[field('等级',item.get('level'))]},
            image_ref(asset_cache,game,'skill',str(entry.get('id') or entry.get('role_id') or '')+'::'+str(item.get('name') or ''),item.get('icon_url'))) for item in found]})
    properties=rows(entry.get('properties'))
    if properties:
        sections.append({'title':'缓存属性','layout':'stats','fields':[field(item.get('name'),item.get('value')) for item in properties
            if isinstance(item.get('name'),str) and not PRIVATE_LABELS.search(item['name'])]})
    return sections


def resolve_role(game, provider, snapshot, name):
    from ..character_search import resolve_character
    return resolve_character(game, name, role_entries(game, snapshot.payload, provider))


def role_card(game, provider, snapshot, name=None, asset_cache=None, *, resolution=None, now=None):
    entries=role_entries(game,snapshot.payload,provider)
    common=dict(footer='更新时间：'+format_time(snapshot.fetched_at)+' · 完整性：'+metadata(snapshot)[2]['value'])
    state=metadata(snapshot)[0]['value']
    if name is not None:
        resolution = resolution if resolution is not None else resolve_role(game,provider,snapshot,name)
        if resolution['status']!='resolved':
            from . import tips
            from ..character_search import character_label
            if resolution['status']=='none':
                from .event_views import moment
                from .overview import _when
                read=moment(snapshot.fetched_at)
                return tips.no_role(game,name,'' if read is None else _when(read,now or datetime.now(BEIJING)).replace('今天 ',''))
            found=[item['entry'] for item in resolution['candidates']]
            return tips.candidates(game,[(character_label(game,entry),'等级未知' if entry.get('level') is None else f"{entry['level']} 级") for entry in found[:tips.MAX_LINES]],
                                   len(found),resolution['status']=='ambiguous')
        entry=resolution['entry']
        return with_image(document('detail',game,label(game,provider)+' · '+text(entry.get('name')),sections=role_sections(game,entry,asset_cache),
            notices=[state],**common),image_ref(asset_cache,game,'role',entry.get('id') or entry.get('role_id') or name,entry.get('icon_url') or entry.get('avatar_url')))
    out=[]
    for entry in entries:
        fields=[field('等级',entry.get('level'))]
        for key,title in (('attribute','属性'),('element','属性'),('chain','共鸣链'),('potential','潜能')):
            if key in entry:fields.append(field(title,entry[key]))
        out.append(with_image({'title':text(entry.get('name')), 'fields':fields},image_ref(asset_cache,game,'role',entry.get('id') or entry.get('role_id') or entry.get('name'),entry.get('icon_url') or entry.get('avatar_url'))))
    return document('list',game,label(game,provider)+' · 角色',sections=[{'title':f'本人角色列表 · {len(entries)} 位','layout':'grid', 'rows':out}],
        notices=[state]+(['当前列表为空。' if snapshot.payload is not None else '暂无数据；请在网站采集角色缓存。'] if not entries else []),**common)


def wuwa_detail_sections(payload,asset_cache=None):
    """getRoleDetail archive shape, kept separate from basic roleData fields."""
    data=obj(payload);sections=[]
    weapon=obj(data.get('weapon_data'));info=obj(weapon.get('weapon'))
    if weapon:
        sections.append(with_image({'title':'当前装备 · 武器','layout':'equipment','fields':[field('名称',info.get('weapon_name')),field('等级',weapon.get('level')),
            field('突破',weapon.get('breach')),field('谐振',weapon.get('reson_level'))]},image_ref(asset_cache,'wuthering_waves','weapon',info.get('weapon_name'),info.get('weapon_icon'))))
    for key,title in (('role_attribute_list','观测属性'),('equip_phantom_attribute_list','声骸属性'),('equip_phantom_add_prop_list','声骸汇总词条')):
        values=[field(item.get('attribute_name'),item.get('attribute_value')) for item in rows(data.get(key))
                if isinstance(item.get('attribute_name'),str) and not PRIVATE_LABELS.search(item['attribute_name'])]
        if values:sections.append({'title':title,'layout':'stats','fields':values})
    skills=rows(data.get('skill_list'))
    if skills:sections.append({'title':'技能','layout':'skills','rows':[with_image({'title':text(obj(item.get('skill')).get('name')),
                  'fields':[field('等级',item.get('level'))]},image_ref(asset_cache,'wuthering_waves','skill',obj(item.get('skill')).get('name'),obj(item.get('skill')).get('icon_url'))) for item in skills]})
    phantom=obj(data.get('phantom_data'))
    if phantom:
        echo_sections=[{'title':'当前装备 · 声骸','layout':'equipment','fields':[field('总 COST',phantom.get('cost'))]}]
        for item in rows(phantom.get('equip_phantom_list')):
            info=obj(item.get('phantom_prop'));fetter=obj(item.get('fetter_detail'))
            values=[field('等级',item.get('level')),field('COST',item.get('cost')),field('套装',fetter.get('name'))]
            for key,prefix in (('main_props','主词条'),('sub_props','副词条')):
                values.extend(field(prefix+' '+text(p.get('attribute_name'),24),p.get('attribute_value')) for p in rows(item.get(key))
                              if isinstance(p.get('attribute_name'),str) and not PRIVATE_LABELS.search(p['attribute_name']))
            echo_sections.append(with_image({'title':'声骸 · '+text(info.get('name')),'layout':'equipment','fields':values},image_ref(asset_cache,'wuthering_waves','echo',info.get('name'),info.get('icon_url'))))
        sections.extend(echo_sections)
    return sections


def long_document(card, requested_page=1,asset_cache=None):
    """Keep complete bounded content on one document; mark every hard-limit omission."""
    output=deepcopy(card);output.pop('page',None)
    output['notices']=output.get('notices',[])[:4]
    if requested_page!=1:output['notices'].append('已改为一次显示完整长图，无需翻页；旧页码指令仍可使用。')
    if asset_cache is not None and output['kind']!='detail' and not output.get('image'):
        with_image(output,image_ref(asset_cache,output['game'],'game',output['game']))
    row_count=field_count=characters=0;clipped=False;sections=[]
    def allowed_fields(items,maximum):
        nonlocal field_count,characters,clipped
        selected=[]
        for item in items:
            cost=len(item['label'])+len(item['value'])+8
            if len(selected)>=maximum or field_count>=360 or characters+cost>22000:
                clipped=True;continue
            selected.append(item);field_count+=1;characters+=cost
        return selected
    for section in output.get('sections',[]):
        if len(sections)>=36:clipped=True;break
        target={key:value for key,value in section.items() if key not in ('fields','rows')}
        characters+=len(target.get('title',''))+8
        target['fields']=allowed_fields(section.get('fields',[]),48)
        target['rows']=[]
        for row in section.get('rows',[]):
            cost=len(row.get('title',''))+len(row.get('subtitle',''))+12
            if row_count>=256 or characters+cost>22000:clipped=True;break
            characters+=cost;row_count+=1
            child={key:value for key,value in row.items() if key!='fields'}
            child['fields']=allowed_fields(row.get('fields',[]),8)
            target['rows'].append(child)
        sections.append(target)
    output['sections']=sections
    if clipped:output['notices'].append('内容超过单张长图显示上限；部分条目或字段已省略，完整内容请到网站查看。')
    return validate_card_document(output)


def asset_refs(card):
    refs={card['image']} if card.get('image') else set()
    for section in card.get('sections',[]):
        if section.get('image'):refs.add(section['image'])
        refs.update(row['image'] for row in section.get('rows',[]) if row.get('image'))
        refs.update(item['image'] for row in section.get('rows',[]) for item in row.get('equipment',[]) if item.get('image'))
    return refs
