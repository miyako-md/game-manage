"""Synthetic QQ planning queries. No live account, network or message delivery."""
from dataclasses import asdict
from datetime import datetime, timezone
import json

import pytest

from game_assistant.draw_plans import _access, Update
from game_assistant.qq.commands import parse_command
from game_assistant.qq.query_routes import QueryBody
from game_assistant.snapshots import SnapshotStore
from tests.test_qq_unified_queries import CachedQuery, IDENTITY, service

NOW = 1_800_000_000_000


def save(store, scope, game, *, goals=True):
    key = (scope.user_id, scope.account_id, scope.role_id, game)
    owner = store, key, 1
    revision = json.loads(_access(owner).body)['revision']
    target = dict(name='样例[CQ:at,qq=123456789]\n<@1> test.com',
                  pool='weapon', pulls=19, deadline=NOW + 3600000)
    plan = dict(balances=dict(currency=1600, limited=0, standard=None,
                              weapon=1980 if game == 'endfield' else 1),
                calibratedAt=NOW, useMoon=False,
                targets=[dict(target, name='已截止', deadline=NOW), target,
                         dict(target, name='其他目标')] if goals else [],
                income=[dict(resource='weapon', amount=1980 if game == 'endfield' else 2, at=NOW+1000),
                        dict(resource='weapon', amount=600000, at=target['deadline']+1)])
    _access(owner, Update(revision=revision,plan=plan))


@pytest.mark.parametrize('game,name,provider', [
    ('wuthering_waves','鸣潮','kuro'), ('nte','异环','tajiduo'), ('endfield','终末地','hypergryph')])
def test_bound_default_role_projection_and_help(tmp_path, game, name, provider):
    query = CachedQuery()
    query.snapshots = SnapshotStore(str(tmp_path/'snapshots.db'))
    other = query.add(game, provider, 'a', {}, default=False)
    scope = query.add(game, provider, 'b', {})
    api = service(query)
    api.clock = lambda: datetime.fromtimestamp(NOW/1000, timezone.utc)
    for raw in [name+'规划',name+' 抽卡规划','规划 '+name]:
        parsed = parse_command(raw)
        assert parsed.command == 'draw_plan' and parsed.game == game
        QueryBody(identity=asdict(IDENTITY), command=parsed.command, game=game)
    assert parse_command(name+'规划 他人').command == 'help'
    assert '[鸣潮] 抽卡规划' in api.query(IDENTITY,'help',game)['text']
    save(query.snapshots, other, game)
    assert '还没有抽卡规划' in api.query(IDENTITY,'draw_plan',game)['text']
    save(query.snapshots, scope, game, goals=False)
    empty = api.query(IDENTITY,'draw_plan',game)['text']
    assert '还没有填目标' in empty and '现在' in empty and '到网站' not in empty.split('填目标')[0]
    save(query.snapshots, scope, game)
    context = {}
    reply = api.query(IDENTITY,'draw_plan',game,image_context=context)['text']
    assert '样例' in reply and '今天 17:00 截止' in reply and '至少' in reply
    planned, enough = {'endfield': (20, 20), 'nte': (20, 10), 'wuthering_waves': (19, 13)}[game]
    assert f'计划抽：{planned} 次' in reply and f'到时够抽：{enough} 次' in reply
    # The goals after the first are listed too; what is due counts no more.
    assert '其他目标' in reply
    assert context['grants'] == [(scope,1)]
    assert not query.reads and not query.refreshes
    for forbidden in ('已截止','[CQ:','123456789','<@','test.com','600000','1600'):
        assert forbidden not in reply and forbidden not in str(context['render_snapshot'])
    query.versions['b'] = None
    assert '样例' not in api.query(IDENTITY,'draw_plan',game)['text']
    query.snapshots._conn.close()


def test_skland_alone_cannot_read_passport_planning():
    query=CachedQuery()
    query.add('endfield','skland','s',{})
    assert '鹰角通行证' in service(query).query(IDENTITY,'draw_plan','endfield')['text']


@pytest.mark.parametrize('game,name,provider', [
    ('wuthering_waves','鸣潮','kuro'), ('nte','异环','tajiduo'), ('endfield','终末地','hypergryph')])
def test_bound_decisions_are_read_only_and_private(game, name, provider):
    query = CachedQuery()
    query.snapshots = SnapshotStore(':memory:')
    other = query.add(game, provider, 'a', {}, default=False)
    scope = query.add(game, provider, 'b', {})
    api = service(query)
    api.clock = lambda: datetime.fromtimestamp(NOW/1000, timezone.utc)
    save(query.snapshots, other, game)
    assert '还没有抽卡规划' in api.query(IDENTITY,'draw_decision',game)['text']
    # Without a plan the odds of a number still have an answer, of that pool alone.
    odds = api.query(IDENTITY,'draw_odds',game,pool='standard',pulls=90)['text']
    assert '你还没有填已垫抽数' in odds and '抽不了指定的' in odds and '现在够抽' not in odds and '计划抽' not in odds
    save(query.snapshots, scope, game)
    writes = query.snapshots._conn.total_changes
    for suffix, expected in [(' 概率 武器 80抽','80 抽：100%'), ('模拟 80','随机模拟'), (' 决策','两个都抽到的概率')]:
        parsed = parse_command(name+suffix)
        selectors = dict(game=parsed.game, pool=parsed.pool, pulls=parsed.pulls)
        QueryBody(identity=asdict(IDENTITY), command=parsed.command, **selectors)
        context = {}
        text = api.query(IDENTITY, parsed.command, image_context=context, **selectors)['text']
        shown = str(context['render_snapshot'])
        assert expected in text and expected.replace('80 抽：100%', "'value': '100'") in shown
        assert context['grants'] == [(scope,1)]
        assert parse_command(context['next_command']) == parsed
        for forbidden in ('已截止','[CQ:','123456789','<@','test.com','600000','1600'):
            assert forbidden not in text and forbidden not in shown
    if game != 'wuthering_waves':
        assert '10 的倍数' in api.query(IDENTITY,'draw_sim',game,pulls=9)['text']
    assert query.snapshots._conn.total_changes == writes
    assert not query.reads and not query.refreshes
    query.snapshots._conn.close()


@pytest.mark.parametrize('raw', ['保底 30','决策 限定','概率 0','模拟 501','模拟 -5','模拟 30 他人'])
def test_unsupported_draw_selectors(raw):
    assert parse_command('鸣潮 '+raw).command == 'help'


@pytest.mark.parametrize('command,options', [
    ('draw_sim',dict(pulls=True)), ('draw_odds',dict(pulls=501)), ('draw_pity',dict(pulls=1)),
    ('draw_decision',dict(pool='weapon')), ('summary',dict(pool='weapon'))])
def test_internal_draw_selector_restrictions(command, options):
    with pytest.raises(ValueError):
        QueryBody(identity=asdict(IDENTITY),command=command,game='nte',**options)
