"""Storage-level checks for multi-window imports, unknown ranks and request boundaries."""
import asyncio
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from game_assistant.api import create_app
from game_assistant.config import Settings
from game_assistant.draw_archive import ArchiveError, DrawArchive
from tests.test_draw_archive import DOC, FIRST, HSR, RAIL


def test_concurrent_import_is_atomic(tmp_path):
    archive = DrawArchive(tmp_path/'ledger.db')
    key = ('owner','arknights')
    preview = archive.change(*key, 'preview', DOC)
    def write(_):
        try:
            return archive.change(*key, 'import', dict(DOC, preview_id=preview['preview_id']))['added']
        except ArchiveError as error:
            return error.status
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sorted(pool.map(write, range(4))) == [2,409,409,409]
    assert archive.profile(*key,DOC['uid'])['records'] == DOC['records']


def test_overlapping_manual_and_exported_seconds_do_not_double_count(tmp_path):
    archive = DrawArchive(tmp_path/'ledger.db')
    key = ('owner','star_rail')
    given = dict(HSR,records=[dict(HSR['records'][0],id='manual:11:20260101000000:0')])
    preview = archive.change(*key,'preview',given)
    archive.change(*key,'import',dict(given, preview_id=preview['preview_id']))
    result = archive.change(*key,'preview',HSR)
    assert result['conflicts'] and not result['added']
    with pytest.raises(ArchiveError):
        archive.change(*key,'import',dict(HSR,preview_id=result['preview_id']))
    assert archive.profile(*key,given['uid'])['records'] == given['records']


def test_all_ranks_unknown_and_exact_30000_limit(tmp_path):
    archive = DrawArchive(tmp_path/'large.db')
    key = ('owner','arknights')
    # 3,000 ten-pulls from one source, including same-second identical items.
    large = dict(DOC,records=[dict(FIRST,id='r'+str(i),order=i%10,rank=None,
                                 time=f'2026-01-02 00:{i//600:02}:{i//10%60:02}') for i in range(30000)])
    preview=archive.change(*key,'preview',large)
    assert preview['added'] == 30000
    archive.change(*key,'import',dict(large,preview_id=preview['preview_id']))
    assert archive.profiles(*key)[0]['high'] == 0
    assert archive.change(*key,'preview',large)['duplicates'] == 30000
    with pytest.raises(ArchiveError):
        archive.change(*key,'preview',DOC)


async def test_link_route_loopback_only_bounded_private_and_single_flight(tmp_path,monkeypatch):
    from game_assistant import star_rail_link
    entered, resume = asyncio.Event(), asyncio.Event()
    async def fetch(url):
        entered.set()
        await resume.wait()
        return {'retcode':0,'data':{'list':[]}}
    monkeypatch.setattr(star_rail_link,'load_history',fetch)
    app = create_app(settings=Settings(db_path=str(tmp_path/'assistant.db')), start_scheduler=False)
    def client(addr):
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app,client=(addr,51234)),
                                 base_url='http://127.0.0.1:8010',headers={'X-Game-Assistant':'1'})
    url = RAIL+'link'
    body = {'url':'test-private'}
    async with client('192.0.2.1') as remote, client('127.0.0.1') as local:
        assert (await remote.post(url,json=body)).status_code == 403
        bad=await local.post(url,json={'url':body})
        assert bad.status_code == 400 and 'test-private' not in bad.text
        assert (await local.post(url,json={'url':'a'*17000})).status_code == 413
        first = asyncio.create_task(local.post(url,json=body))
        await asyncio.wait_for(entered.wait(),5)
        try:
            assert (await local.post(url,json=body)).status_code == 429
        finally:
            resume.set()
        response=await first
        assert response.status_code == 200 and response.headers['cache-control']=='no-store'
        assert (await local.get(RAIL+'profiles')).json()['profiles']==[]


def test_changed_arknights_labels_do_not_duplicate_the_same_timestamp_and_position(tmp_path):
    archive = DrawArchive(tmp_path/'ledger.db')
    key = ('owner','arknights')
    preview = archive.change(*key,'preview',DOC)
    archive.change(*key,'import',dict(DOC,preview_id=preview['preview_id']))
    changed = [dict(FIRST,id='old-format',banner='另一期'),dict(FIRST,id='new-format',itemId='char_1')]
    result=archive.change(*key,'preview',dict(DOC,records=changed))
    assert (result['added'],result['duplicates'],result['conflicts']) == (0,1,1)
    assert archive.profile(*key,DOC['uid'])['records']==DOC['records']


@pytest.mark.parametrize('value',['authkey＝demo','Authorization: Bearer demo','password=demo','https：//example.invalid'])
def test_no_private_literals_in_selected_fields(tmp_path,value):
    archive = DrawArchive(tmp_path/'ledger.db')
    with pytest.raises(ArchiveError):
        archive.change('owner','arknights','preview',dict(DOC,records=[dict(FIRST,name=value)]))


def test_reject_overlong_manual_batch_at_same_timestamp_even_from_backup(tmp_path):
    archive=DrawArchive(tmp_path/'ledger.db')
    batch=[dict(FIRST,id='manual:normal:'+str(i),order=i) for i in range(11)]
    with pytest.raises(ArchiveError):
        archive.change('owner','arknights','preview',dict(DOC,records=batch))
