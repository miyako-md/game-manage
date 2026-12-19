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
    assert name+' 规划' in api.query(IDENTITY,'help',game)['text']
    save(query.snapshots, other, game)
    assert '尚未保存规划' in api.query(IDENTITY,'draw_plan',game)['text']
    save(query.snapshots, scope, game, goals=False)
    assert '暂无未截止目标' in api.query(IDENTITY,'draw_plan',game)['text']
    save(query.snapshots, scope, game)
    context = {}
    reply = api.query(IDENTITY,'draw_plan',game,image_context=context)['text']
    assert '样例' in reply and '1 小时' in reply and '至少' in reply
    assert ('20 / 20 抽' if game=='endfield' else '13 / 19 抽') in reply
    assert ('预计缺口：0 抽' if game=='endfield' else '预计缺口：6 抽') in reply
    assert context['grants'] == [(scope,1)]
    assert not query.reads and not query.refreshes
    for forbidden in ('其他目标','已截止','[CQ:','123456789','<@','test.com','600000'):
        assert forbidden not in reply and forbidden not in str(context['render_snapshot'])
    query.versions['b'] = None
    assert '样例' not in api.query(IDENTITY,'draw_plan',game)['text']
    query.snapshots._conn.close()


def test_skland_alone_cannot_read_passport_planning():
    query=CachedQuery()
    query.add('endfield','skland','s',{})
    assert '鹰角通行证' in service(query).query(IDENTITY,'draw_plan','endfield')['text']
