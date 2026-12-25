"""Industrial Endfield reports keep source uncertainty and offline boundaries."""
from copy import deepcopy
from dataclasses import asdict

import pytest
from pydantic import ValidationError

from game_assistant.qq.assets import PublicAssetCache
from game_assistant.qq.cards import card_to_text, image_references
from game_assistant.qq.commands import parse_command
from game_assistant.qq.endfield_presentation import operator_document
from game_assistant.qq.presentation import long_document
from game_assistant.qq.query_routes import QueryBody
from tests.test_qq_endfield_reports import sheet, snapshot, synthetic_account
from tests.test_qq_unified_queries import CachedQuery, IDENTITY, service, no_external_network


def synthetic_honor(count=12):
    return {'availability': {'honor': True}, 'achievements': {'count': count+2,
        'medals': [{'achievementData': {'id': f'medal_{index}', 'name': f'合成勋章{index:02}'},
                    'level': index%4, 'isPlated': index%2==0, 'obtainTs': 1792026000 if index else None}
                   for index in range(count)]}}


@pytest.mark.parametrize('raw',['终末地 光荣之路','终末地勋章','勋章 终末地','终末地 奖章'])
def test_honor_commands_are_endfield_only(raw):
    parsed=parse_command(raw)
    assert parsed.command=='honor' and parsed.game=='endfield'
    QueryBody(identity=asdict(IDENTITY),command=parsed.command,game=parsed.game)
    assert parse_command('鸣潮 勋章').command=='help'
    with pytest.raises(ValidationError):QueryBody(identity=asdict(IDENTITY),command='honor',game='nte')


def test_honor_uses_default_skland_snapshot_and_keeps_all_observed_medals():
    query=CachedQuery();query.add('endfield','hypergryph','hg',{'account':synthetic_honor(25)})
    query.add('endfield','skland','sk',{'account':synthetic_honor()})
    query.add('endfield','skland','other',{'account':synthetic_honor(20)},default=False)
    context={};reply=service(query).query(IDENTITY,'honor','endfield',image_context=context)
    assert [(scope.account_id,cap) for scope,cap in query.reads]==[('sk','account')]
    assert query.refreshes==[] and len(context['grants'])==1
    assert context['render_snapshot']['kind']=='medals' and len(context['render_snapshot']['display_data']['rows'])==12
    assert '合成勋章11' in reply['text'] and '档案写的是 14 枚，这里按读到的 12 枚列出' in reply['text']
    assert '合成勋章00：0 级，已镀层，时间未知' in reply['text']


def test_honor_unknown_empty_and_stale_states_remain_distinct():
    # Never read: no picture that says 0, the command answers that there is nothing yet.
    assert sheet('medals',snapshot({'achievements':{'medals':[]}}))==(None,None)
    query=CachedQuery();query.add('endfield','skland','sk',{'account':{'achievements':{'medals':[]}}})
    assert '还没有读到奖章' in service(query).query(IDENTITY,'honor','endfield')['text']
    empty=card_to_text(sheet('medals',snapshot({'availability':{'honor':True},'achievements':{'count':0,'medals':[]}}))[1])
    assert '奖章 0 枚，还没有奖章' in empty
    assert '最近一次读取失败，数据停在' in card_to_text(sheet('medals',snapshot(synthetic_honor(),state='error'))[1])
    assert '其余 284 枚没有列出' in card_to_text(sheet('medals',snapshot(synthetic_honor(300)))[1])


def test_honor_icons_only_use_safe_refs_and_do_not_modify_source():
    source=synthetic_honor(2);before=deepcopy(source)
    source['achievements']['medals'][0]['achievementData']['initIcon']='https://example.invalid/private.png'
    source['achievements']['medals'][1]['achievementData']['initIcon']='https://web.hycdn.cn/public/medal.png?token=private'
    before=deepcopy(source)
    content,card=sheet('medals',snapshot(source))
    assert not any(row.get('icon') for row in content['rows']) and not image_references(long_document(card))
    assert source==before and 'private' not in str(content) and 'private' not in str(card)


def test_portrait_catalog_precedes_avatar_url():
    cache=PublicAssetCache();source=synthetic_account()
    operator=source['operators'][1]
    operator['avatar_url']='https://web.hycdn.cn/public/small-avatar.png'
    card=long_document(operator_document(snapshot(source),'佩丽卡',cache),asset_cache=cache)
    portrait_ref=cache.ref_for('endfield','portrait','佩丽卡')
    avatar_ref=cache.register_url(operator['avatar_url'])
    assert card['image']==portrait_ref and card['sections'][0]['image']==avatar_ref
    assert set(image_references(card))=={portrait_ref,avatar_ref}
