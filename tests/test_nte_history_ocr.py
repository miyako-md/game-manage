import httpx
import pytest
from fastapi import FastAPI

from game_assistant import nte_history_ocr
from game_assistant.api_security import install_api_security
from game_assistant.config import Settings
from game_assistant.nte_gacha import GachaError, GachaStore
from game_assistant.nte_gacha_routes import install_nte_gacha_routes
from tests.test_nte_gacha import document


def test_columns_confidence_page_and_special_rewards():
    def cell(x, y, text, score=.99):
        return ([[x, y]] * 4, text, score)
    parsed = nte_history_ocr.parse([
        cell(500, 350, '限定棋盘'), cell(410, 420, '道具名称'),
        cell(250, 500, '集点赠礼'), cell(410, 500, '合成奖励', .54), cell(560, 500, '1'),
        cell(720, 500, '2026/9/16'), cell(790, 500, '12:01:03'), cell(500, 850, '第3页共8页'),
    ], 1000, 1000)
    assert (parsed['page'], parsed['total'], parsed['pool']) == (3, 8, 'Lottery_LimitedCharacter')
    row, = parsed['rows']
    assert row['name'] == '合成奖励' and row['kind'] == 'points_gift'
    assert row['timestamp'] == '2026-09-16 12:01:03' and row['confidence'] == .54
    assert not nte_history_ocr.parse([], 100, 100)['rows']


@pytest.mark.asyncio
async def test_screenshot_local_only_no_store_or_ledger_write(tmp_path, monkeypatch):
    app = FastAPI()
    app.state.settings = settings = Settings(db_path=str(tmp_path/'test.db'), nte_role_id='77')
    install_api_security(app, settings)
    install_nte_gacha_routes(app, settings)
    called = []
    def fake(raw):
        called.append(len(raw))
        return {'rows': []}
    monkeypatch.setattr(nte_history_ocr, 'recognize', fake)
    path = '/api/nte/gacha/screenshot'
    headers = {'X-Game-Assistant': '1', 'Content-Type': 'image/png'}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://127.0.0.1') as client:
        assert (await client.post(path)).status_code == 403
        assert (await client.post(path, headers={**headers, 'Content-Type':'application/json'})).status_code == 415
        assert (await client.post(path, headers=headers, content=b'x'*(8*1024*1024+1))).status_code == 413
        result = await client.post(path, headers=headers, content=b'fixture')
        assert result.json() == {'rows': []} and result.headers['cache-control'] == 'no-store'
        assert app.state.nte_gacha.summary('77')['total_records'] == 0
    transport = httpx.ASGITransport(app=app, client=('192.0.2.1', 9999))
    async with httpx.AsyncClient(transport=transport, base_url='http://127.0.0.1') as client:
        assert (await client.post(path, headers=headers, content=b'x')).status_code == 403
    assert called == [7]


@pytest.mark.parametrize('ocr_first', [True, False])
def test_ocr_ticket_and_mixed_source_collision(tmp_path, ocr_first):
    store = GachaStore(tmp_path/'ledger.db')
    options = dict(identity_confirmed=True, latest_confirmed=True, continuity_confirmed=True)
    ocr = document()
    ocr.pop('user_uid')
    for index, row in enumerate(ocr['records']):
        row['uid'] = f'ocr:{index}'
    first, second = (ocr, document()) if ocr_first else (document(), ocr)
    preview = store.preview('77', first, **options)
    assert store.summary('77')['total_records'] == 0
    if ocr_first:
        assert 'SCREENSHOT_OCR' in preview['warnings']
    with pytest.raises(GachaError):
        store.import_document('77', first, preview_id='bad', **options)
    other = store.preview('77', second, **options)
    store.import_document('77', first, preview_id=preview['preview_id'], **options)
    assert store.preview('77', first, **options)['duplicates'] == 4
    if ocr_first:
        assert 'resolve_source_gaps' in store.summary('77')['pools'][0]['pity']['missing_requirements']
    with pytest.raises(GachaError, match='同秒'):
        store.preview('77', second, **options)
    with pytest.raises(GachaError, match='同秒'):
        store.import_document('77', second, preview_id=other['preview_id'], **options)
    assert store.summary('77')['total_records'] == 4
