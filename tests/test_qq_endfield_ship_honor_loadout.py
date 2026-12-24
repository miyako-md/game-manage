"""Observed ship conversion, bounded medal categories and scoped tactical items."""
from copy import deepcopy

import pytest

from game_assistant.adapters.endfield.skland_parse import parse_operator
from game_assistant.qq.assets import PublicAssetCache
from game_assistant.qq.cards import card_to_text
from game_assistant.qq.endfield_presentation import operator_document
from game_assistant.qq.presentation import long_document
from tests.test_qq_endfield_cached_details import fixture
from tests.test_qq_endfield_reports import sheet, snapshot, synthetic_account
from tests.test_qq_endfield_visual_honor import synthetic_honor
from tests.test_qq_unified_queries import CachedQuery, IDENTITY, service, no_external_network


def category_honor(categories=4,each=3):
    source=synthetic_honor(categories*each)
    for index,medal in enumerate(source['achievements']['medals']):
        group=index//each
        medal['achievementData'].update(name=f'合成分类 {group+1} · 勋章 {index%each+1}',
            cateName=f'合成类别 {group+1}' if group else None)
    return source


def test_observed_game_color_spans_are_display_only_without_resolving_parameters():
    from game_assistant.qq.endfield_presentation import _tactical_effect_text
    source = synthetic_account()
    effect = ('每秒回复<@ba.vup>{triggerheal2:0%}</>生命值。'
              '<@tips.purple>支援主控干员</> · <@tips.orange>恢复次数</>；'
              '未知 <foo>原文</foo> 与 {count:0} 保留。')
    source['operators'][0]['tactical_item'] = {
        'name': '合成战术道具', 'active_effect': effect, 'passive_effect': None,
    }
    before = deepcopy(source)
    assert _tactical_effect_text('<@unknown>原文</>') == '<@unknown>原文</>'
    card = operator_document(snapshot(source), '陈千语')
    fields = next(section for section in card['sections']
                  if section.get('category') == 'ef_tactical')['fields']
    prose = ''.join(field['value'] for field in fields if field['label'].startswith('主动效果'))
    assert prose == ('每秒回复{triggerheal2:0%}生命值。支援主控干员 · 恢复次数；'
                     '未知 <foo>原文</foo> 与 {count:0} 保留。')
    assert source == before


@pytest.mark.parametrize('mood,trust,expected_mood,expected_trust',[
    (0,0,'0%','信赖 0%，友好'),(6250.129,1064,'62.5%','信赖 163%，亲近'),
    (6255,996,'62.6%','信赖 158%，亲近'),(10000,1500,'100%','信赖 200%，信任'),
    (10001,None,'','信赖未知'),(None,300,'','信赖 100%，亲近')])
def test_ship_percentages_share_rounding_hide_raw_values_and_keep_unknown(mood,trust,expected_mood,expected_trust):
    source=synthetic_account()
    source['ship']=[{'name':'合成舱室','operators':[{'charId':'char_000','physicalStrength':mood,'favorability':trust}]}]
    # Older embedded reports cannot override current conversion from raw facts.
    source['report']={'ship':{'rooms':[{'operators':[{'mood_percent':999}]}]}}
    before=deepcopy(source);content,card=sheet('ship',snapshot(source))
    row=content['rooms'][0]['people'][0];text=card_to_text(card)
    assert (row['value'],row['text'])==(expected_mood,expected_trust)
    # An unknown mood has no bar and is never the low one; the raw values of the source are not shown.
    assert (row.get('now') is None)==(expected_mood=='') and row['low']==(mood==0)
    assert ('心情未知' in text)==(expected_mood=='')
    assert not any(str(value) in str(content) for value in (6250.129,6255,1064,996,10001))
    assert '数据更新于 10:30，心情会继续变化' in text and '非官方模型换算' in text and source==before


def test_honor_groups_include_unknown_and_do_not_mutate_observations():
    source=category_honor();before=deepcopy(source)
    content,card=sheet('medals',snapshot(source));text=card_to_text(card)
    assert {row['name']:row['value'] for row in content['kinds']}=={'合成类别 2':'3','合成类别 3':'3','合成类别 4':'3','未分类':'3'}
    # The medals without a category always come last.
    assert content['kinds'][-1]['name']=='未分类' and len(content['rows'])==12
    assert source==before and '没有列出' not in text


def test_honor_stress_real_query_keeps_all_category_counts_before_the_newest_medals():
    query=CachedQuery();query.add('endfield','skland','sk',{'account':category_honor(8,40)})
    context={};reply=service(query).query(IDENTITY,'honor','endfield',image_context=context)
    content=context['render_snapshot']['display_data']
    assert len(content['kinds'])==8 and all(row['value']=='40' for row in content['kinds'])
    assert len(content['rows'])==16 and content['more']=='其余 304 枚没有列出。'
    for row in content['kinds']:assert row['name']+'：40 枚' in reply['text']
    assert reply['text'].index('各分类')<reply['text'].index('最近获得') and '304 枚没有列出' in reply['text'] and len(reply['text'])<=1800
    assert query.refreshes==[]


def test_honor_excess_categories_are_added_up_instead_of_vanishing():
    content,card=sheet('medals',snapshot(category_honor(20,2)))
    assert len(content['kinds'])==9 and content['kinds'][-1]['name']=='其余分类'
    assert sum(int(row['value']) for row in content['kinds'])==40
    assert '其余分类：24 枚' in card_to_text(card)


def test_tactical_item_is_consumed_from_only_same_scope_detail_and_fingerprinted(tmp_path):
    query,scope,grant,bundle,scoped=fixture(tmp_path)
    cached=scoped._service._operator_cache['c1']['operator']
    cached['tactical_item']=parse_operator({'tacticalItem':{'tacticalItemData':{
        'name':'合成战术道具','rarity':{'value':0},'activeEffect':'恢复 {amount} 点，仅记录原文。',
        'passiveEffect':'合成被动说明','iconUrl':'https://example.invalid/private.png'}}})['tactical_item']
    before=deepcopy(cached);context={}
    reply=service(query).query(IDENTITY,'roles','endfield',role_name='佩丽卡',image_context=context)
    assert '合成战术道具' in reply['text'] and '稀有度：0' in reply['text'] and '{amount}' in reply['text']
    assert '配装抓取时间：2026-10-14 08:00' in reply['text'] and 'private.png' not in str(context['card'])
    cached['tactical_item']['name']='合成新道具';updated={}
    service(query).query(IDENTITY,'roles','endfield',role_name='佩丽卡',image_context=updated)
    assert context['fingerprints'][1]!=updated['fingerprints'][1] and cached['weapon']==before['weapon']
    assert query.refreshes==[]


def test_legacy_independent_detail_cannot_relabel_tactical_item_from_account(tmp_path):
    query,scope,grant,bundle,scoped=fixture(tmp_path)
    query.data[('sk','account')].payload['operators'][0]['tactical_item']={'name':'档案道具'}
    context={};service(query).query(IDENTITY,'roles','endfield',role_name='佩丽卡',image_context=context)
    section=next(section for section in context['card']['sections'] if section.get('category')=='ef_tactical')
    assert section['fields']==[{'label':'状态','value':'未采集'}]
    assert '档案道具' not in str(context['card'])


def test_long_tactical_effects_are_measured_and_omissions_are_explicit():
    source=synthetic_account();source['operators'][0]['tactical_item']={
        'name':'合成长名称战术道具 · 用于排版验收','rarity':0,'active_effect':'合成长文效果。'*100,
        'passive_effect':'原始参数 {value} 不进行推算。'}
    card=long_document(operator_document(snapshot(source),'陈千语',PublicAssetCache()))
    section=next(section for section in card['sections'] if section.get('category')=='ef_tactical')
    assert len([field for field in section['fields'] if field['label'].startswith('主动效果')])==4
    assert all(len(field['value'])<=180 for field in section['fields'])
    assert any('过长效果已省略尾部' in notice for notice in card['notices'])
