import pytest

from game_assistant.draw_decisions import decide
from game_assistant.snapshots import SnapshotStore
from tests.test_draw_plans import HEADERS, local, plan
from tests.test_private_data_isolation import A, B, cloud_fixture


def test_deadlines_priority_repeated_pool_and_shared_income():
    data = plan()
    data.update(pity={'limited': {'pity': 79, 'guaranteed': True}},
                targets=[dict(name=str(d), pool='limited', deadline=d, pulls=10)
                         for d in (2, 20, 12, 15)],
                income=[dict(resource='limited', amount=7, at=d) for d in (2, 20, 21)])
    out = decide('wuthering_waves', data, 2)
    first, second, third = out['targets']
    assert first['index'] == 1 and first['probability'] == 1 and first['guaranteeGap'] == 0
    assert second['reset'] and second['current'] == 0 and second['projected'] == 7
    assert third['projected'] == 0 and out['joint'] == 0
    assert out['pulls'] == 10 and out['selected']['calibrated']


def test_weapon_batches_and_quotas():
    data = plan()
    data['targets'][1]['pulls'] = 13
    data['balances'].update(weapon=9, currency=160 * 21)
    result = decide('nte', data, 0)
    assert result['targets'][1]['required'] == 20
    assert result['targets'][1]['projected'] == 10
    data['balances']['weapon'] = 3959
    result = decide('endfield', data, 0)
    assert result['targets'][1]['projected'] == 10
    assert not result['selected']['calibrated']


@pytest.mark.parametrize('game,provider', [('endfield','hypergryph'),('wuthering_waves','kuro'),('nte','tajiduo')])
def test_cloud_preview_private_no_writes(tmp_path, game, provider):
    client, _, bundle, _ = cloud_fixture(tmp_path, game, provider)
    bundle.snapshots = SnapshotStore(str(tmp_path/'snapshots.db'))
    path = f'/api/accounts/{A.account_id}/roles/{A.role_id}/draw-plan'
    other = f'/api/accounts/{B.account_id}/roles/{B.role_id}/draw-plan'
    first = client.get(path).json()
    data = dict(first, plan=dict(plan(), pity={'limited':dict(pity=10)}))
    body = dict(data, pool='limited', pulls=100, simulate=True)
    assert client.post(other, json=body).status_code == 404
    preview = client.post(path, json=body)
    assert preview.headers['cache-control'] == 'no-store'
    assert preview.json()['simulation']['pulls'] == 100
    assert preview.json()['selected']['calibrated']
    assert client.get(path).json() == first
    saved = client.put(path, json=data).json()
    assert client.post(path, json=body).status_code == 409
    assert saved['plan']['pity'] == data['plan']['pity']
    legacy = client.put(path, json=dict(saved, plan=plan())).json()
    assert legacy['plan']['pity'] == data['plan']['pity']
    assert client.put(path, json=dict(legacy, plan=dict(plan(), pity={}))).json()['plan']['pity'] == {}


def test_local_preview_constraints(local):
    client, _ = local
    path = '/api/nte/draw-plan'
    body = dict(client.get(path).json(), pool='weapon', pulls=10, plan=plan())
    assert client.post(path, json=body).status_code == 403
    for n in (True, 0, 1, 19, 501):
        assert client.post(path, json=dict(body, pulls=n), headers=HEADERS).status_code == 422
    for invalid in ({'pity':True}, {'pity':0, 'guaranteed':False}, {'pity':60}, {'pity':10, 'progress':0}):
        data = dict(body, plan=dict(plan(), pity={'weapon':invalid}))
        assert client.post(path, json=data, headers=HEADERS).status_code == 422
    assert client.post(path, json=body, headers=HEADERS).status_code == 200
