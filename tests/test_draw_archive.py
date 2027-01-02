"""Round trips through the local and cloud APIs used by the two dashboards."""
import pytest
from fastapi.testclient import TestClient
from game_assistant.api import create_app
from game_assistant.cloud_app import create_cloud_app
from game_assistant.config import Settings
from tests.test_account_queries import cloud_settings
from tests.test_identity import write

ROOT = '/api/draw-archive/'
AK, RAIL = ROOT+'arknights/', ROOT+'star_rail/'
FIRST = dict(id='h:20260101:0', pool='normal', banner='标准寻访', name='桃金娘', rank=4,
             time='2026-01-01 00:00:00', order=0)
LAST = dict(FIRST, id='h:20260101:1', order=1, name='能天使', rank=6, isNew=True)
DOC = dict(uid='10001234', timezone=8, records=[FIRST, LAST])
HSR = dict(uid='10001234', timezone=8, records=[
    dict(FIRST, id='9007199254740993002', pool='11', banner='角色活动跃迁', name='希儿', rank=5),
    dict(FIRST, id='9007199254740993001', pool='11', banner='角色活动跃迁', name='丹恒')])


@pytest.fixture
def client(tmp_path):
    settings = Settings(db_path=str(tmp_path/'local.db'), wuwa_enabled=False, nte_enabled=False, endfield_enabled=False)
    with TestClient(create_app(settings=settings, start_scheduler=False), base_url='http://127.0.0.1:8010',
                    headers={'X-Game-Assistant':'1'}) as local:
        yield local


def preview(client, root=AK, doc=DOC):
    response = client.post(root+'preview', json=doc)
    assert response.status_code == 200, response.text
    return response.json()


def accept(client, root=AK, doc=DOC):
    response = client.post(root+'import', json=dict(doc, preview_id=preview(client, root, doc)['preview_id']))
    assert response.status_code == 200, response.text
    return response.json()


def test_archive_registration_preview_roundtrip_delete(client):
    games = client.get('/api/games').json()
    assert {g['game_id'] for g in games} == {'arknights', 'star_rail'}
    assert all(g['capabilities'] == ['gacha'] and g['credentials_configured'] for g in games)
    assert preview(client)['added'] == 2
    assert client.get(AK+'profiles').json() == {'profiles': []}
    assert accept(client)['added'] == 2
    assert preview(client)['duplicates'] == 2
    assert accept(client)['added'] == 0
    profile = client.get(AK+'profiles/10001234').json()
    assert profile['records'] == DOC['records']
    assert client.get(RAIL+'profiles').json() == {'profiles':[]}
    snap = '/api/games/arknights/snapshot/gacha'
    assert client.get(snap).json()['payload']['high'] == 1
    assert client.post(AK+'delete', json={'uid':DOC['uid'], 'revision':'old'}).status_code == 409
    assert client.post(AK+'delete', json={'uid':DOC['uid'], 'revision':profile['revision']}).is_success
    assert client.get(AK+'profiles/10001234').status_code == 404
    assert client.get(snap).json()['payload']['total'] == 0


def test_readonly_views_and_preview_leave_legacy_schema_and_poll_tables_alone(client):
    from game_assistant.private_routes import local_route_inventory
    inventory = [entry for entry in local_route_inventory(client.app) if entry['path'].startswith(ROOT)]
    assert len(inventory) == 9
    for route in inventory:
        assert route['cloud_policy'] == ('disabled' if route['path'].endswith(('/link','/portal')) else 'authenticated_user')
        assert route['category'] == ('private_query' if route['method']=='GET' else 'private_modify')
    store = client.app.state.store
    sets = lambda: store._conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    original = sets()
    assert not store._conn.execute("SELECT name FROM sqlite_master WHERE name='draw_archive'").fetchall()
    assert client.get(AK+'profiles').json()['profiles'] == []
    assert client.get('/api/games/arknights/snapshot/gacha').json()['payload']['total']==0
    assert client.post('/api/games/arknights/refresh').is_success
    assert client.get('/api/status').json()['collection']==[]
    assert preview(client)['added']==2
    assert sets()==original
    accept(client)
    assert store.get('arknights','gacha') is None
    assert store.get_poll_status('arknights','gacha') is None
    assert client.get('/api/games/arknights/snapshot/gacha').json()['payload']['total']==2


def test_optional_metadata_additions_do_not_block_next_rail_import(client):
    accept(client,RAIL,HSR)
    extra=dict(HSR['records'][0],itemId='1000',kind='角色')
    added=dict(extra,id='9007199254740993003')
    update=dict(HSR,records=[extra,added])
    result=accept(client,RAIL,update)
    assert (result['added'],result['duplicates'],result['conflicts'])==(1,1,0)
    assert result['added_sample']==[2]


def test_long_ids_never_coerced_and_account_isolation(client):
    accept(client, RAIL, HSR)
    accept(client, RAIL, dict(HSR, uid='20000000'))
    assert len(client.get(RAIL+'profiles').json()['profiles']) == 2
    profile = client.get(RAIL+'profiles/10001234').json()
    assert [r['id'] for r in profile['records']] == ['9007199254740993001','9007199254740993002']
    assert preview(client, RAIL, dict(HSR, records=HSR['records'] * 2))['duplicates'] == 4
    assert client.post(RAIL+'preview', json=dict(HSR, timezone=-5)).status_code == 409


@pytest.mark.parametrize('change', [{'time':'2026-01-01 01:00:00'}, {'rank':4}, {'itemId':'wrong'}])
def test_disputed_id_in_one_import_marks_every_copy_before_skipping(client, change):
    first, other = HSR['records']
    rows = [first, dict(first, itemId='1001'), other, dict(first, **change)]
    data = dict(HSR, records=rows)
    result = preview(client, RAIL, data)
    assert result['conflict_rows'] == [1, 2, 4]
    assert (result['added'], result['duplicates'], result['conflicts']) == (1, 0, 3)
    assert result['added_sample'] == [3]
    assert client.post(RAIL+'import', json=dict(data, preview_id=result['preview_id'])).status_code == 409
    assert client.get(RAIL+'profiles').json() == {'profiles':[]}


def test_preview_binds_payload_account_revision_and_blocks_conflicts(client):
    token = preview(client)['preview_id']
    for update in ({'uid':'9'}, {'records':[FIRST]}):
        assert client.post(AK+'import', json={**DOC, **update, 'preview_id':token}).status_code == 409
    accept(client)
    assert client.post(AK+'import', json=dict(DOC, preview_id=token)).status_code == 409
    conflict = dict(DOC, records=[dict(LAST, rank=4),dict(FIRST,id='different',time='2026-01-02 00:00:00')])
    result = preview(client, AK, conflict)
    assert result['conflicts'] == 1
    assert result['conflict_rows']==[1]
    assert client.post(AK+'import', json=dict(conflict,preview_id=result['preview_id'])).status_code == 409
    assert client.get(AK+'profiles/10001234').json()['records'] == DOC['records']


@pytest.mark.parametrize('patch', [
    {'token':'never-echo'}, {'uid':'../escape'}, {'rank':True}, {'rank':7}, {'order':-1}, {'pool':'11'},
    {'time':'2026-02-29 00:00:00'}, {'name':'https://example.invalid/?authkey=never-echo'}, {'id':1.1},
])
def test_no_unvalidated_record_or_credential_reaches_storage(client, patch):
    response = client.post(AK+'preview', json=dict(DOC,records=[dict(FIRST,**patch)]))
    assert response.status_code == 400 and 'never-echo' not in response.text
    assert client.get(AK+'profiles').json()['profiles'] == []


def test_plan_cannot_overwrite_import_or_cross_uid(client):
    accept(client)
    p = client.get(AK+'profiles/10001234').json()
    body = dict(uid=p['uid'], revision=p['revision'],
                plan={'currency':6100,'tickets':3,'extra':2,'goal':48,'target':'下一期','income':3000})
    assert client.post(AK+'plan',json=body).is_success
    assert client.post(AK+'plan',json=body).status_code == 409
    p = client.get(AK+'profiles/10001234').json()
    assert p['plan'] == body['plan'] and p['records'] == DOC['records']
    assert client.post(AK+'plan', json=dict(body, uid='1')).status_code == 404


def test_local_origin_and_bounds(client):
    client.headers.pop('X-Game-Assistant')
    assert client.post(AK+'preview',json=DOC).status_code == 403
    client.headers['X-Game-Assistant'] = '1'
    assert client.post(AK+'preview',content='{'*4000).status_code == 400
    assert client.post(AK+'preview',content=b'x'*(8*1024**2+1)).status_code == 413
    assert client.get(ROOT+'other/profiles').status_code == 404


def test_cloud_requires_auth_and_csrf_no_link_and_no_cross_user_access(tmp_path):
    app = create_cloud_app(cloud_settings(tmp_path), start_scheduler=False)
    admin = app.state.identity.bootstrap_admin('owner','Admin-password-123')
    with TestClient(app,base_url='https://cloud.example') as c:
        assert c.get(AK+'profiles').status_code == 401
        assert write(c, '/api/identity/login', {'username':'owner','password':'Admin-password-123'}).is_success
        assert c.post(AK+'preview',json=DOC).status_code == 403
        assert c.get(AK+'profiles').status_code == 401
        c.headers['X-Archive-User'] = admin.user_id
        token = write(c, AK+'preview', DOC).json()['preview_id']
        assert write(c, AK+'import', dict(DOC,preview_id=token)).is_success
        assert write(c, RAIL+'link', {'url':'never-echo'}).status_code == 404
        assert write(c, RAIL+'portal', {'action':'status'}).status_code == 404
        invitation = app.state.identity.create_invite(admin)
        response = write(c,'/api/identity/register',{'username':'other','password':'Admin-password-234','invite':invitation})
        assert response.is_success
        # A previous tab can still hold the first user's read-only file handle.
        # Even the new session's fresh CSRF token must not let that tab read or write.
        assert c.get(AK+'profiles').status_code == 401
        assert write(c, AK+'preview', DOC).status_code == 401
        c.headers['X-Archive-User'] = response.json()['user_id']
        assert c.get(AK+'profiles').json() == {'profiles':[]}
        assert c.get(AK+'profiles/10001234').status_code == 404
        assert write(c, AK+'import', dict(DOC,preview_id=token)).status_code == 409
        assert write(c, AK+'preview', dict(DOC,user_id=admin.user_id)).status_code == 400
