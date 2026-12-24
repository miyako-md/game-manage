"""Endfield's six reports, projected from shared domain facts into safe QQ cards.

This module never reads credentials, contacts upstream services or joins game
identities. Only existing scoped snapshots and the public image cache enter it.
"""
from datetime import datetime
import re

from game_assistant.endfield_reports import build_endfield_report

from . import presentation as view

SLOTS = {'bodyEquip': '护甲', 'armEquip': '护手', 'firstAccessory': '配件一', 'secondAccessory': '配件二'}


def _tactical_effect_text(raw):
    # Observed game color spans are formatting, not part of the effect prose.
    # Keep unknown markup and parameter placeholders; never interpret HTML.
    return re.sub(r'<@(?:ba\.vup|tips\.(?:purple|orange))>([^<>]*)</>', r'\1', raw)


def _image(cache, kind, item):
    # Game instance IDs and official-site catalog keys are separate namespaces.
    # Exact public names provide a fallback, never fuzzy aliases or a guessed
    # gender for the default Endministrator name.
    # Portraits are reviewed catalog assets, never an enlarged avatar URL.
    if kind == 'portrait':
        for identity in (item.get('char_id'), item.get('id'), item.get('name')):
            if identity is not None:
                ref = view.image_ref(cache, 'endfield', kind, identity)
                if ref:
                    return ref
        return _image(cache, 'role', item)
    ref = view.image_ref(cache, 'endfield', kind, url=item.get('avatar_url') or item.get('icon_url'))
    if ref:
        return ref
    for identity in (item.get('char_id'), item.get('id'), item.get('name')):
        if identity is not None:
            ref = view.image_ref(cache, 'endfield', kind, identity)
            if ref:
                return ref
    return None


def _metric(label, data, current='current', maximum='total'):
    return view.metric_field(label, data.get(current), data.get(maximum))


def _footer(snapshot, report=None):
    footer = '更新时间：' + view.format_time(snapshot.fetched_at)
    if report and report.get('observed_at'):
        footer += ' · 观测时间：' + view.format_time(report['observed_at'])
    return footer + ' · 北京时间'


def _notice(snapshot):
    return [view.metadata(snapshot)[0]['value']]


def _section(title, *, fields=None, rows=None, layout='stats', category=None):
    section = {'title': title, 'layout': layout, 'fields': fields or [], 'rows': rows or []}
    if category:
        section['category'] = category
    return section


def _missing(snapshot, key, label):
    if view.obj(view.obj(snapshot.payload).get('availability')).get(key) is not True:
        return label + '尚未采集；请在网站采集后查询。'
    return '本次成功快照的' + label + '列表为空。'


# Measured in the A-renderer (single column, 1080 px): a war season with two weeks of four groups
# is ~2200 px (four weeks ~4300), a monument record ~1000 (six groups ~1450), an honor ~140.
CHALLENGE_IMAGE_RECORDS = {'war': 1, 'monument': 3, 'crisis': 3}
CHALLENGE_IMAGE_HONORS = 6


def _latest(items, limit, key):
    """The newest ``limit`` items in their original order; upstream order when any time is unknown."""
    if len(items) <= limit: return items
    times = [item.get(key) for item in items]
    if not all(isinstance(value, str) and value for value in times): return items[:limit]
    keep = set(sorted(range(len(items)), key=lambda index: times[index], reverse=True)[:limit])
    return [item for index, item in enumerate(items) if index in keep]


def challenge_image_reports(reports):
    """QQ image projection: each kind's latest records and honors; ``summary`` keeps full counts.

    The website keeps the full lists. Unavailable kinds have no records and stay unknown.
    """
    capped = []; parts = []
    for report in reports:
        kind = report.get('kind'); limit = CHALLENGE_IMAGE_RECORDS.get(kind)
        if limit is None: capped.append(report); continue
        records = _latest(report['records'], limit, 'start_at')
        honors = _latest(report['honors'], CHALLENGE_IMAGE_HONORS, 'first_pass_at')
        label, unit = {'war': ('战争', '个赛季'), 'monument': ('丰碑', '条记录'), 'crisis': ('危机', '条记录')}[kind]
        if len(records) < len(report['records']):
            parts.append(f"{label}最近 {limit} {unit}（共 {len(report['records'])}）")
        if len(honors) < len(report['honors']):
            parts.append(f"战争荣誉最近 {CHALLENGE_IMAGE_HONORS} 条（共 {len(report['honors'])}）")
        capped.append({**report, 'records': records, 'honors': honors})
    notices = ['挑战图片最多展示' + '、'.join(parts) + '；完整列表请到网站查看。'] if parts else []
    return capped, notices


def overview_document(snapshot, asset_cache=None, *, focus=None):
    report = build_endfield_report(view.obj(snapshot.payload), fetched_at=snapshot.fetched_at)
    overview = report['overview']; base = overview['base']; stamina = overview['stamina']
    fields = [_metric('理智', stamina, maximum='maximum'), view.time_field('恢复满时间', stamina.get('expected_full_at'))]
    if focus != 'progress':
        fields += [view.field('账号等级', base.get('level')), view.field('探索等级', base.get('world_level'))]
    sections = [_section('森空岛档案 · ' + view.text(base.get('name')), fields=fields, category='ef_overview')]
    if focus != 'stamina':
        tasks = []
        for item in overview['progress']:
            values = [_metric('进度', item, current='cur'), view.field('剩余', item.get('remaining'))]
            tasks.append({'title': view.text(item.get('name')), 'fields': values})
        sections.append(_section('日常与通行证', rows=tasks, layout='rows', category='ef_tasks'))
        todos = overview['todos']
        task_progress = [item for item in overview['progress'] if item['id'] in ('daily', 'weekly')]
        known_ids = {item['id'] for item in task_progress if item['remaining'] is not None}
        empty_status = ('已同步的每日与每周任务已完成' if known_ids == {'daily', 'weekly'} else
                        '已同步任务暂无待办，部分进度未知' if known_ids else '任务进度未知')
        sections.append(_section('已知待办', fields=[view.field(view.text(item.get('name')), '还差 ' + view.text(item.get('remaining')))
                                                   for item in todos] or [view.field('状态', empty_status)], category='ef_todos'))
    if focus is None:
        training = report['training']['summary']; regions = report['regions']['summary']; ship = report['ship']['summary']
        sections.append(_section('干员与建设', fields=[view.field('已采集干员', training.get('listed_count')),
            view.field('平均等级（已知）', training.get('average_level')), view.field('地区', regions.get('region_count')),
            view.field('据点', regions.get('settlement_count')), view.field('舱室', ship.get('room_count')),
            view.field('有驻守的舱室', ship.get('staffed_rooms'))], category='ef_infrastructure'))
    title = '终末地 · 理智' if focus == 'stamina' else '终末地 · 日常进度' if focus == 'progress' else '终末地 · 今日总览'
    return view.document('summary', 'endfield', title, sections=sections, notices=_notice(snapshot),
                         subtitle='森空岛档案 · 本人默认角色', footer=_footer(snapshot, report))


def training_document(snapshot, asset_cache=None):
    report = build_endfield_report(view.obj(snapshot.payload), fetched_at=snapshot.fetched_at)
    training = report['training']; summary = training['summary']; entries = training['items']
    values = [view.field('已采集干员', summary.get('listed_count')), view.field('账号声明干员数', summary.get('declared_count')),
              view.field('等级已知', summary.get('known_levels')), view.field('平均等级（已知）', summary.get('average_level'))]
    items = []
    for item in entries:
        row = {'title': view.text(item.get('name'),96), 'subtitle': '稀有度 ' + view.text(item.get('rarity')),
               'fields': [view.field('等级', item.get('level')), view.field('精英阶段', item.get('evolve_phase')),
                          view.field('潜能', item.get('potential'))]}
        items.append(view.with_image(row, _image(asset_cache, 'role', item)))
    notices = _notice(snapshot)
    if not items: notices.append(_missing(snapshot, 'operators', '干员'))
    return view.document('list', 'endfield', '终末地 · 全员练度', sections=[_section('练度统计', fields=values, category='ef_training'),
        _section('全部干员 · 等级降序', rows=items, layout='grid', category='ef_roster')], notices=notices,
        subtitle='森空岛档案 · 等级、精英阶段与潜能固定展示', footer=_footer(snapshot, report))


def operator_document(snapshot, name, asset_cache=None, *, detail=None, now=None):
    report = build_endfield_report(view.obj(snapshot.payload), fetched_at=snapshot.fetched_at)
    matches = [item for item in report['training']['items'] if item.get('name') == name]
    if len(matches) != 1:
        from . import tips
        from .event_views import moment
        from .overview import _when
        read = moment(snapshot.fetched_at)
        if not matches:
            return tips.no_role('endfield', name, '' if read is None else _when(read, now or datetime.now(view.BEIJING)).replace('今天 ', ''))
        return tips.candidates('endfield', [(name, '等级未知' if row.get('level') is None else f"{row['level']} 级") for row in matches[:tips.MAX_LINES]], len(matches), True)
    item = matches[0]
    equipment_source=item
    detail_fields=[]
    detail_notice='未找到独立详情缓存，当前配装取自档案快照。'
    if detail is not None:
        cached=view.obj(detail.payload)
        same_id=bool(item.get('id')) and cached.get('id')==item['id']
        if same_id:
            # Basic stats and acquisition time stay anchored to the account observation.
            # Only equipment fields come from this separately-timed detail.
            equipment_source={**item,**{key:cached[key] for key in ('weapon','equipment','skills','tactical_item') if key in cached}}
            # Legacy independent details predate this field. Do not relabel an
            # account-snapshot item with the independent detail's older time.
            equipment_source['tactical_item']=cached.get('tactical_item')
            observed=view.format_time(detail.fetched_at);account_time=view.format_time(snapshot.fetched_at)
            older=observed!='未知' and account_time!='未知' and observed<account_time
            state=('最近读取失败，显示旧详情' if detail.state not in ('ok','success') else
                   '已观测详情；早于当前档案' if older else '已观测详情；非实时状态')
            detail_fields=[view.time_field('档案抓取时间',snapshot.fetched_at),view.time_field('配装抓取时间',detail.fetched_at),
                           view.field('配装状态',state)]
            detail_notice='基础资料与获得时间来自档案；配装来自同一干员的独立详情。'
        elif detail.payload is None:
            detail_fields=[view.field('配装状态','最近读取失败，未取得独立详情'),view.time_field('配装抓取时间',detail.fetched_at)]
            detail_notice='独立详情尚无成功观测；当前配装仍取自档案快照。'
        else:
            detail_notice='独立详情与所选干员标识不匹配，已忽略；当前配装取自档案快照。'
    weapon = view.obj(equipment_source.get('weapon')); gem = view.obj(weapon.get('gem'))
    fields = [view.field(label, item.get(key)) for key, label in (
        ('level', '等级'), ('rarity', '稀有度'), ('evolve_phase', '精英阶段'), ('potential', '潜能'),
        ('profession', '职业'), ('property', '属性'))]
    fields.append(view.time_field('获得时间', item.get('obtained_at')))
    portrait = _image(asset_cache, 'portrait', item)
    # Keep a separately-prefetched small avatar as the portrait failure fallback.
    sections = [view.with_image(_section('干员资料', fields=fields, layout='detail', category='ef_operator'), _image(asset_cache, 'role', item))]
    if detail_fields:sections.append(_section('配装观测来源',fields=detail_fields, category='ef_provenance'))
    if weapon:
        sections.append(view.with_image(_section('武器 · ' + view.text(weapon.get('name')), layout='equipment', fields=[
            view.field('等级', weapon.get('level')), view.field('精炼', weapon.get('refine_level')),
            view.field('突破', weapon.get('breakthrough_level')), view.field('稀有度', weapon.get('rarity'))], category='ef_weapon'),
            _image(asset_cache, 'weapon', weapon)))
    else: sections.append(_section('武器', fields=[view.field('状态', '未采集')], category='ef_weapon'))
    if gem:
        sections.append(view.with_image(_section('基质 · ' + view.text(gem.get('name')), layout='equipment',
            rows=[{'title': view.text(term.get('name')), 'fields': [view.field('原始数值', term.get('cost'))]}
                  for term in view.rows(gem.get('terms'))], category='ef_gem'), _image(asset_cache, 'gem', gem)))
    else: sections.append(_section('基质', fields=[view.field('状态', '未采集')], category='ef_gem'))
    equipment = view.rows(equipment_source.get('equipment')); gear = []
    for key, label in SLOTS.items():
        found = [entry for entry in equipment if entry.get('slot') == key]
        if not found:
            gear.append({'title': label, 'subtitle': '未采集', 'fields': []}); continue
        for entry in found:
            gear.append(view.with_image({'title': view.text(entry.get('name')), 'subtitle': label,
                'fields': [view.field('等级', entry.get('level')), view.field('稀有度', entry.get('rarity'))]},
                _image(asset_cache, 'equipment', entry)))
    # Unfamiliar saved slots remain visible after the four known assembly slots.
    # Their names/artwork cannot be discarded or assigned to a guessed position.
    for entry in equipment:
        if entry.get('slot') not in SLOTS:
            gear.append(view.with_image({'title': view.text(entry.get('name')),
                'subtitle': '槽位 · '+view.text(entry.get('slot')),
                'fields': [view.field('等级', entry.get('level')), view.field('稀有度', entry.get('rarity'))]},
                _image(asset_cache, 'equipment', entry)))
    sections.append(_section('四件装备', rows=gear, layout='equipment', category='ef_equipment'))
    skills = view.rows(equipment_source.get('skills'))
    sections.append(_section('技能', layout='skills', rows=[view.with_image({'title': view.text(skill.get('name')),
        'fields': [view.field('等级', skill.get('level'))]+([view.field('专精',skill['mastery'])] if skill.get('mastery') is not None else [])}, _image(asset_cache, 'skill', skill)) for skill in skills],
        fields=[] if skills else [view.field('状态', '未采集')], category='ef_skills'))
    tactical=view.obj(equipment_source.get('tactical_item'))
    tactical_clipped=False
    if tactical:
        fields=[view.field('稀有度',tactical.get('rarity'))]
        for key,label in (('active_effect','主动效果'),('passive_effect','被动效果')):
            raw=tactical.get(key)
            effect=view.text(_tactical_effect_text(raw),641) if isinstance(raw,str) and raw.strip() else '未采集'
            tactical_clipped=tactical_clipped or len(effect)>640
            effect=effect[:640]
            for index in range(0,len(effect),160):
                fields.append({'label':label+(' · 续 '+str(index//160+1) if index else ''),'value':effect[index:index+160]})
        sections.append(view.with_image(_section('战术道具 · '+view.text(tactical.get('name')),fields=fields,
            category='ef_tactical'),_image(asset_cache,'tactical',tactical)))
    else:
        sections.append(_section('战术道具',fields=[view.field('状态','未采集')],category='ef_tactical'))
    notices=[view.metadata(snapshot)[0]['value'],
        '部分部位暂无配装数据。',detail_notice]
    if tactical:
        notices[1]+='战术效果保留原文与参数。'+('过长效果已省略尾部，完整内容请到网站查看。' if tactical_clipped else '')
    card = view.document('detail', 'endfield', '终末地 · ' + view.text(name), sections=sections,
        notices=notices,
        subtitle='森空岛档案 · 干员与已观测配装', footer=_footer(snapshot, report))
    return view.with_image(card, portrait)
