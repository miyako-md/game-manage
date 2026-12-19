"""No upstream access: all discovery examples use a synthetic index."""
import json
from unittest.mock import AsyncMock

import pytest
import respx

from game_assistant.guide_discovery import CATALOG, ROOT, WUWA_ROOT, check_index, check_wuwa_index, discover
from game_assistant.guide_jobs import GuideJob
from game_assistant.wuwa_guide_updates import GuideUpdates
from tests.test_cloud_public_tools import cloud, login


def index():
    rows = json.loads(CATALOG.read_text(encoding='utf-8'))['guides']
    names = {row['name'] for row in rows}
    assert len(names) == len({row['id'] for row in rows}) == len(rows) >= 36
    for row in rows:
        assert row['url'].startswith('https://') and row['weapons'] and row['advice']
        assert row['teamUrl'].startswith('https://') and row['teams']
        for team in row['teams']:
            assert len(set(team)) == len(team) == 4 and row['name'] in team and set(team) <= names
    return ''.join(f'<a href="/zh/endfield/characters/{r["id"]}/" data-name="{r["name"]} alias"></a>' for r in rows)


def test_index_safely_reports_unreviewed_new_entries():
    html = index()
    assert discover(html) == []
    with pytest.raises(ValueError):
        discover('<html>challenge</html>')
    assert discover(html + '<a href="//example.org" data-name="恶意"></a>'
                    '<a href="/zh/endfield/characters/../" data-name="恶意"></a>'
                    '<a href="/zh/endfield/characters/new/" data-name="新干员 new"></a>') == [
        dict(title='新干员 · 养成与配装', name='新干员', url=ROOT+'new/', published_at=None)]


async def test_scheduled_check_and_cache_survive_restart_and_invalid_index(tmp_path):
    path = tmp_path/'cache.db'
    def job():
        task = GuideJob(GuideUpdates(path), None, None, endfield_check=check_index)
        task._wuwa = AsyncMock(return_value=None)
        task._tower = AsyncMock(return_value='fresh')
        task._nte = AsyncMock(return_value=0)
        return task
    with respx.mock as mock:
        route = mock.get(ROOT).respond(200, text=index()+'<a href="/zh/endfield/characters/new/" data-name="新"></a>')
        assert await job().run() == 'ok'
        valid = job().endfield_candidates()
        assert valid['checked_at'] and valid['new_posts'][0]['name'] == '新'
        route.respond(302, headers={'Location': 'https://example.org/'})
        assert await job().run() == 'partial'
        assert route.call_count == 2
        assert job().endfield_candidates() == valid


@pytest.mark.parametrize('path', ['/api/public/endfield/guides','/api/public/wuwa/guides/discovery'])
def test_guide_endpoint_authenticated_and_cache_only(cloud, path):
    app, client, _, _ = cloud
    assert client.get(path).status_code == 401
    login(client)
    assert client.get(path).json() == {'new_posts': [], 'checked_at': None}


async def test_wuwa_does_not_guess_ids_or_mix_forms_or_games(tmp_path, monkeypatch):
    monkeypatch.setattr('game_assistant.guide_jobs.guide_roster', lambda: [
        dict(name='漂泊者', attribute='导电'), dict(name='漂泊者', attribute='导电'),
        dict(name='秧秧', attribute='气动')])
    html = ('<a href="/zh/wuwa/characters/rover/" data-name="漂泊者·导电"></a>'
            '<a href="/zh/wuwa/characters/yy/" data-name="秧秧"></a>'
            '<a href="/zh/wuwa/characters/new-form/" data-name="秧秧·玄翎 extra"></a>'
            '<a href="/zh/endfield/characters/skip/" data-name="小刻"></a>')
    task = GuideJob(GuideUpdates(tmp_path/'cache.db'), None, None, wuwa_check=check_wuwa_index,
                    endfield_check=AsyncMock(return_value=[]))
    task._wuwa = AsyncMock(return_value=None)
    task._tower = AsyncMock(return_value='fresh')
    task._nte = AsyncMock(return_value=0)
    with respx.mock as mock:
        route = mock.get(WUWA_ROOT).respond(200, text=html)
        assert await task.run() == 'ok'
        initial = task.wuwa_candidates()
        assert initial['new_posts'] == [dict(name='秧秧·玄翎', title='秧秧·玄翎 · 养成与配装',
                                              url=WUWA_ROOT+'new-form/', published_at=None)]
        assert task.endfield_candidates()['new_posts'] == []
        route.respond(503)
        assert await task.run() == 'partial'
        assert task.wuwa_candidates() == initial
        assert task._wuwa.await_count == task.endfield_check.await_count == 2
