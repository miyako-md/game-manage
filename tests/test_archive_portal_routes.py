"""Only an explicit same-device action may open a first-party browser window."""
from contextlib import closing
from unittest.mock import AsyncMock, Mock

from fastapi.testclient import TestClient
import pytest

from game_assistant.api import create_app
from game_assistant.config import Settings
from game_assistant.star_rail_portal import Portal, PortalError

PATH = '/api/draw-archive/star_rail/'
BASE = 'http://127.0.0.1:8010'
LOCAL = ('127.0.0.1', 8010)
HEADERS = {'X-Game-Assistant': '1'}
SAVED = {'available': True, 'busy': False, 'regions': {
    'cn': {'uid': '101010101', 'bound': True, 'saved': True},
    'os': {'uid': '', 'bound': False, 'saved': False},
}}


@pytest.fixture
def service(tmp_path, monkeypatch):
    status = Mock(return_value=SAVED)
    act = AsyncMock(return_value={**SAVED, 'region':'cn', 'summary': {
        'uid':'101010101','pools':[{'label':'角色活动跃迁','pity':0,'records':[]}],'recent':[]}})
    monkeypatch.setattr(Portal, 'handle', act)
    monkeypatch.setattr(Portal, 'status', status)
    config = Settings(db_path=str(tmp_path/'game.db'), star_rail_enabled=True,
                      wuwa_enabled=False, nte_enabled=False, endfield_enabled=False)
    app = create_app(settings=config, start_scheduler=False)
    with closing(app.state.store._conn):
        yield app, status, act


def test_local_explicit_only_and_separate_summary(service):
    app, status, act = service
    with TestClient(app, base_url=BASE, client=LOCAL, headers=HEADERS) as client:
        assert client.get(PATH+'profiles').json() == {'profiles': [], 'portal':SAVED}
        assert client.post(PATH+'portal', json={'action':'status'}).json()==SAVED
        act.assert_not_awaited()
        for action in ('login','refresh','forget'):
            body = {'action':action, 'region':'cn', 'expected_uid':'101010101'}
            result = client.post(PATH+'portal',json=body)
            assert result.is_success and 'no-store' in result.headers['cache-control']
            assert result.json()['summary']['pools'][0]['pity']==0
            act.assert_awaited_with(body)
        assert client.get(PATH+'profiles').json()['profiles']==[]
        assert not app.state.store._conn.execute("SELECT 1 FROM sqlite_master WHERE name='draw_archive'").fetchone()
        status.side_effect=PortalError('storage')
        assert client.get(PATH+'profiles').json()=={'profiles':[]}
        assert client.post(PATH+'portal',json={'action':'status'}).status_code==500


@pytest.mark.parametrize(('host','headers'), [
    ('192.0.2.3',HEADERS),('127.0.0.1',{}),('127.0.0.1',{**HEADERS,'Origin':'https://invalid.example'}),
])
def test_remote_and_origin_guards(service,host,headers):
    app, status, act = service
    with TestClient(app,base_url=BASE,client=(host, 8088), headers=headers) as client:
        assert client.post(PATH+'portal',json={'action':'login','region':'cn'}).status_code==403
        if host!='127.0.0.1':
            assert client.get(PATH+'profiles').json()=={'profiles':[]}
        status.assert_not_called(); act.assert_not_awaited()


def test_body_limit_and_error_mapping(service):
    app, status, act = service
    with TestClient(app,base_url=BASE,client=LOCAL,headers=HEADERS) as client:
        assert client.post(PATH+'portal',json={'action':'x'*1024}).status_code==413
        assert client.post(PATH+'portal',content='[]').status_code==400
        act.assert_not_awaited()
        for error, code in [(RuntimeError('secret-details'),502),(PortalError('mismatch'),409),
                            (PortalError('unsupported'),422),(PortalError('unavailable'),503)]:
            act.side_effect=error
            result=client.post(PATH+'portal',json={'action':'refresh','region':'cn','expected_uid':'101010101'})
            assert result.status_code==code
            assert 'secret-details' not in result.text
