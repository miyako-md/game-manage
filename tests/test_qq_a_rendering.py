"""Selected long-image behavior and lifetime boundaries, without private data."""
import asyncio
from datetime import datetime
from io import BytesIO
import os
import threading

from PIL import Image
import pytest

from game_assistant.accounts.models import AccountScope,QueryResult
from game_assistant.qq.browser_rendering import BrowserRenderer
from game_assistant.qq.render_snapshot import calendar_snapshot
from game_assistant.qq.rendering import RenderingPageUnavailable

NOW=datetime.fromisoformat('2026-10-18T12:00:00+08:00')


async def test_cancelled_encoder_owns_its_cpu_worker_until_finished(monkeypatch):
    from game_assistant.qq import a_rendering
    started=threading.Event();finish=threading.Event()
    def encode(*args):
        started.set();finish.wait(2)
        return b'fixture',{}
    monkeypatch.setattr(a_rendering,'encode_sheet',encode)
    renderer=BrowserRenderer()
    task=asyncio.create_task(renderer._a_encode(b'fixture'))
    try:
        assert await asyncio.to_thread(started.wait,1)
        task.cancel();await asyncio.sleep(.01)
        assert not task.done()
        finish.set()
        with pytest.raises(asyncio.CancelledError):await task
    finally:
        finish.set();await asyncio.gather(task,return_exceptions=True)
        await renderer.aclose()


async def test_real_a_calendar_one_image_cached_and_account_context_disposed():
    executable=os.environ.get('QQ_RENDER_TEST_EXECUTABLE');font=os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:pytest.skip('Set isolated Chromium/font paths for native acceptance')
    renderer=BrowserRenderer(executable_path=executable,font_path=font)
    scope=AccountScope('fixture-a','account-a','role-a')
    events=[{'name':f'完整活动 {i}','category':'限时活动','start_at':'2026-10-01T00:00:00+08:00',
             'end_at':'2026-11-20T00:00:00+08:00','source_name':'官方公告'} for i in range(12)]
    snap=calendar_snapshot({'nte':QueryResult(events,NOW.isoformat(),'ok',True)},NOW)
    value=QueryResult({'text':'合成检查','render_snapshot':snap,'snapshot_fingerprints':['a'*64]},NOW.isoformat(),'ok',True)
    try:
        image=await renderer.render_summary_async(scope,value,budget_seconds=10)
        assert image.page==image.total_pages==1
        assert Image.open(BytesIO(image)).size[0]<=1080
        assert renderer.last_state['layout_issues']==0 and renderer.last_state['missing_assets']==['scene-nte']  # this renderer has no web-art folder
        assert await renderer._a_page.locator('#app').inner_text()==''
        assert await renderer.render_summary_async(scope,value,budget_seconds=10) is image
        other=AccountScope('fixture-b','account-b','role-b')
        assert renderer.cache_key(other,value)!=renderer.cache_key(scope,value)
        snap['page']=2
        with pytest.raises(RenderingPageUnavailable):await renderer.render_summary_async(scope,value,budget_seconds=10)
        renderer.invalidate_account(scope.user_id,scope.account_id)
        assert not renderer.cache
    finally:await renderer.aclose()
    assert renderer._browser is None and renderer._a_page is None


@pytest.mark.parametrize('case',['guide_hint','retired'])
async def test_real_a_bare_guide_and_retired_notices_render_one_clean_image(case,tmp_path):
    from game_assistant.qq.guides import reply
    from game_assistant.qq import tips
    from game_assistant.qq.render_snapshot import tip_snapshot
    executable=os.environ.get('QQ_RENDER_TEST_EXECUTABLE');font=os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:pytest.skip('Set isolated Chromium/font paths for native acceptance')
    snap=tip_snapshot(reply(None,None,NOW)[0] if case=='guide_hint' else tips.retired('endfield','终末地 角色'),NOW)
    value=QueryResult({'text':'合成检查','render_snapshot':snap,'snapshot_fingerprints':['a'*64]},NOW.isoformat(),'ok',True)
    renderer=BrowserRenderer(executable_path=executable,font_path=font)
    try:
        image=await renderer.render_summary_async(AccountScope('fixture','account','role'),value,budget_seconds=10)
        assert image.page==image.total_pages==1
        assert Image.open(BytesIO(image)).size[0]<=1080
        state=renderer.last_state
        assert state['state']=='ready' and not state['overflow'] and state['layout_issues']==0
        # No kept scenes are given here, so each is named as missing and a plain ground stands in.
        assert set(state['missing_assets'])<={'wuwa-scene-shorekeeper','nte-card-nanally','人物图','scene-endfield','scene-face-endfield'}
        (tmp_path/f'{case}.png').write_bytes(bytes(image))
    finally:await renderer.aclose()
