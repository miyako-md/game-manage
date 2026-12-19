"""Offline checks for draw plan ownership, validation and stale edits."""
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from game_assistant.api_security import install_api_security
from game_assistant.config import Settings
from game_assistant.draw_plans import install_local_draw_plans
from game_assistant.snapshots import SnapshotStore
from tests.test_private_data_isolation import A, B, cloud_fixture


def plan():
    return dict(balances=dict(currency=1600, limited=0, standard=None, weapon=1, moon=None),
                calibratedAt=1777777777000, useMoon=False,
                targets=[dict(name='目标甲', pool='limited', pulls=20, deadline=1893456000000),
                         dict(name='目标乙', pool='weapon', pulls=10, deadline=1799988888000)],
                income=[dict(resource='currency', amount=160, at=1788888888000)])


@pytest.mark.parametrize('game,provider', [('endfield','hypergryph'),('wuthering_waves','kuro'),('nte','tajiduo')])
def test_cloud_owner_revision_reauth_and_clear(tmp_path, game, provider):
    client, app, bundle, connection = cloud_fixture(tmp_path, game, provider)
    bundle.snapshots = SnapshotStore(str(tmp_path/'snapshots.db'))
    path = f'/api/accounts/{A.account_id}/roles/{A.role_id}/draw-plan'
    other = f'/api/accounts/{B.account_id}/roles/{B.role_id}/draw-plan'
    assert client.get(other).status_code == 404
    first = client.get(path)
    assert first.headers['cache-control'] == 'no-store'
    assert first.json()['plan'] is None
    update = dict(first.json(), plan=plan())
    assert client.put(other, json=update).status_code == 404
    saved = client.put(path, json=update).json()
    assert saved['plan'] == plan()
    assert saved['revision'] != update['revision']
    assert client.put(path, json=update).status_code == 409
    bundle.snapshots._conn.close()
    bundle.snapshots = SnapshotStore(str(tmp_path/'snapshots.db'))
    assert client.get(path).json() == saved
    connection.execute("UPDATE grants SET version=version+1")
    connection.commit()
    assert client.put(path, json=saved).status_code == 409
    current = client.get(path).json()
    assert current['plan'] == plan()
    cleared = client.put(path, json=dict(current, plan=None)).json()
    assert cleared['plan'] is None
    assert client.put(path, json=update).status_code == 409
    connection.execute("UPDATE grants SET state='revoked'")
    connection.commit()
    assert client.get(path).status_code == 404
    assert client.put(path, json=cleared).status_code == 404


@pytest.fixture
def local(tmp_path):
    app = FastAPI()
    settings = Settings(wuwa_role_id='77',wuwa_server_id='cn',nte_role_id='77',
                        endfield_role_id='77',auth_allowed_origins=['http://testserver'])
    app.state.settings = settings
    app.state.registry = SimpleNamespace(get=lambda game: SimpleNamespace(credentials_configured=True))
    app.state.store = SnapshotStore(str(tmp_path/'local.db'))
    app.state.auth = SimpleNamespace(account_generation=lambda game: 1)
    install_local_draw_plans(app)
    install_api_security(app, settings)
    return TestClient(app), settings


HEADERS = {'X-Game-Assistant': '1'}


@pytest.mark.parametrize('game,key', [('nte','nte_role_id'),('wuwa','wuwa_server_id'),
                                      ('endfield','endfield_channel'),('endfield','endfield_server_id')])
def test_local_scope_switch(local, game, key):
    client, settings = local
    path = f'/api/{game}/draw-plan'
    original = getattr(settings, key)
    update = dict(client.get(path).json(), plan=plan())
    if game == 'wuwa':
        update['plan']['balances']['moon'] = 123
        update['plan']['useMoon'] = True
    assert client.put(path, json=update).status_code == 403
    setattr(settings, key, 'different')
    assert client.put(path, json=update, headers=HEADERS).status_code == 409
    setattr(settings, key, original)
    assert client.put(path, json=update, headers=HEADERS).json()['plan'] == update['plan']
    setattr(settings, key, 'different')
    assert client.get(path).json()['plan'] is None
    setattr(settings, key, original)
    assert client.get(path).json()['plan'] == update['plan']


def test_invalid_and_oversize(local):
    client, settings = local
    path = '/api/nte/draw-plan'
    first = client.get(path).json()
    value = plan()
    target = value['targets'][0]
    for patch in [dict(balances=dict(value['balances'],limited=True)),dict(useMoon=True),
                  dict(balances=dict(value['balances'],moon=0)),dict(income=[dict(value['income'][0],resource='moon')]),
                  dict(income=value['income']*51),dict(targets=[target]*21),dict(targets=[dict(target,pulls=0)]),
                  dict(targets=[dict(target,name='  ')]),dict(targets=[dict(target,deadline=-1)]),
                  dict(role_id='other'),dict(calibratedAt='2026')]:
        body = dict(first,plan={**value, **patch})
        assert client.put(path,json=body,headers=HEADERS).status_code == 422
    assert client.put(path,content=b' '*32769,headers=HEADERS).status_code == 413
    assert client.get(path).json() == first
    settings.nte_role_id = ''
    assert client.get(path).status_code == 401

@pytest.mark.parametrize('game', ['wuthering_waves', 'nte', 'endfield'])
def test_summary_matches_first_live_goal_and_receipt_cutoff(game):
    from game_assistant.draw_plans import summarize_plan
    now = 1_800_000_000_000
    data = plan()
    data['balances'].update(currency=159, limited=None, weapon=1979, moon=1)
    data['useMoon'] = game == 'wuthering_waves'
    data['targets'][0]['deadline'] = now
    data['targets'][1].update(deadline=now + 10, pulls=13)
    data['income'] = [dict(resource='weapon', amount=1, at=now + dt) for dt in (0, 10, 11)]
    result = summarize_plan(game, data, now)
    assert result['uncertainPools']['limited']
    assert result['available']['limited'] == int(game == 'wuthering_waves')
    target = result['target']
    assert target['name'] == '目标乙'
    expected = (20, 0, 10, 10) if game == 'endfield' else (20, 20, 20, 0) if game == 'nte' else (13, 13, 13, 0)
    assert tuple(target[k] for k in ('required', 'current', 'projected', 'gap')) == expected
    assert summarize_plan(game, data, now + 10)['target'] is None


def test_draw_summary_uses_only_the_authorized_plan(tmp_path):
    from game_assistant.draw_plans import read_scoped_plan
    client, app, bundle, _ = cloud_fixture(tmp_path, 'nte', 'tajiduo')
    bundle.snapshots = SnapshotStore(str(tmp_path/'snapshots.db'))
    path = f'/api/accounts/{A.account_id}/roles/{A.role_id}/draw-plan'
    assert read_scoped_plan(bundle.snapshots, A, 'nte') is None
    assert client.put(path, json=dict(client.get(path).json(), plan=plan())).status_code == 200
    assert read_scoped_plan(bundle.snapshots, A, 'nte') == plan()
    assert read_scoped_plan(bundle.snapshots, B, 'nte') is None
    assert read_scoped_plan(bundle.snapshots, A, 'endfield') is None
    bundle.snapshots._conn.close()
