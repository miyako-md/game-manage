"""Basic commands: safe pictures from cached data, and their real drawing."""
import json
import base64
from io import BytesIO
import os
from datetime import datetime
from types import SimpleNamespace

import pytest

from game_assistant.accounts.models import QueryResult
from game_assistant.qq import render_snapshot as shared
from tests.test_qq_unified_queries import CachedQuery, IDENTITY, service

NOW=datetime.fromisoformat('2026-10-15T12:00:00+08:00')


def test_original_article_links_stay_exact_without_allowing_private_urls():
    for url in ('https://www.kurobbs.com/forum/post/1234567001','https://www.kurobbs.com/forum/post/1234567002'):
        assert shared.safe_article_url(url)==url
    for url in ('http://127.0.0.1/private','file:///C:/secret','https://user:secret@www.kurobbs.com/forum/post/1',
        'https://www.kurobbs.com/forum/post/1?token=secret','https://evil.invalid/news/1',
        'https://www.kurobbs.com/forum/../private','https://www.kurobbs.com/C:/Users/private'):
        assert shared.safe_article_url(url) is None


@pytest.mark.parametrize('game,provider,cap,payload',[
 ('nte','tajiduo','progress',{'schema_version':1,'completed':0,'total':100,'gold':None}),
 ('wuthering_waves','kuro','exploration',{'country_groups':[{'name':'区域','progress':None}]}),
 ('endfield','hypergryph','gacha',{'schema_version':1,'total':3,'complete':False,'pools':[{'key':'E_CharacterGachaPoolType_Standard','label':'基础寻访','total':3,'six_star':0}]}),
 ('wuthering_waves','kuro','roles',[{'role_id':1304,'name':'今汐','level':0}]),
])
def test_cached_data_commands_have_a_picture_without_detail_fetch(game,provider,cap,payload):
    query=CachedQuery();query.add(game,provider,'private-account',{cap:payload})
    context={};api=service(query)
    reply=api.query(IDENTITY,cap,game,image_context=context)
    value=context['render_snapshot']
    if cap=='roles':assert value['kind']=='roster' and value['display_data']['entries']
    elif cap=='gacha':assert value['kind']=='pulls' and [pool['name'] for pool in value['display_data']['pools']]==['基础寻访']
    # Unknown stays unknown and 0 stays 0.
    elif cap=='progress':assert value['kind']=='achievements' and value['display_data']['hero']['value']=='0'
    else:assert value['kind']=='lands' and [(row['name'],row['word'],row['now']) for row in value['display_data']['small']]==[('区域','未知',None)] and '未知' in reply['text']
    assert 'private-account' not in json.dumps(value)
    assert 'text' in reply
    assert len(context['grants'])==1 and context['fingerprints']


def test_endfield_named_operator_uses_only_selected_cached_operator():
    query=CachedQuery();query.add('endfield','skland','private-account',{'account':{'base':{'name':'昵称','role_id':'PRIVATE'},'operators':[{'id':'1','name':'陈千语','level':0},{'id':'2','name':'另一干员'}]}})
    context={};service(query).query(IDENTITY,'roles','endfield',role_name='陈千语',image_context=context)
    value=context['render_snapshot']
    assert value['kind']=='role' and value['display_data']['entry']=={'name':'陈千语','level':0} and value['display_data']['observed'] is None
    assert '另一干员' not in json.dumps(value,ensure_ascii=False)
    assert 'PRIVATE' not in json.dumps(value)



def test_shared_full_roster_does_not_inherit_legacy_document_clipping_notices():
    query=CachedQuery();query.add('wuthering_waves','kuro','private-account',{'roles':[{'role_id':i,'name':f'合成角色{i:03}','level':0} for i in range(300)]})
    context={};service(query).query(IDENTITY,'roles','wuthering_waves',image_context=context)
    value=context['render_snapshot']
    assert value['kind']=='roster' and len(value['display_data']['entries'])==300 and {row['level'] for row in value['display_data']['entries']}=={0}
    assert not any(word in json.dumps(value,ensure_ascii=False) for word in ('省略','缓存快照'))


@pytest.mark.parametrize('command',['status','refresh'])
def test_structural_responses_have_their_own_pictures(command):
    query=CachedQuery();query.add('nte','tajiduo','private-account',{'stamina':{'current':0}})
    context={};service(query).query(IDENTITY,command,'nte' if command=='refresh' else None,image_context=context)
    assert context['render_snapshot']['kind']=={'status':'account','refresh':'tip'}[command]
    assert '覆盖待核验' not in json.dumps(context['render_snapshot'],ensure_ascii=False)


@pytest.mark.parametrize('command',['events','recent_events'])
def test_the_former_event_words_are_drawn_as_the_calendar_and_keep_their_text(command):
    from game_assistant.qq.event_views import event_document
    from game_assistant.qq.query_routes import QqQueryService
    raw=[{'name':'分期活动','phases':[
        {'start_at':'2026-10-15T03:00:00Z','end_at':'2026-10-15T05:00:00Z'},
        {'start_at':'2026-10-16T00:00:00+08:00','end_at':'2026-10-18T00:00:00+08:00'}]},
        {'name':'窗口右边界','start_at':'2026-10-18T12:00:00+08:00'},
        {'name':'窗口外','start_at':'2026-10-18T12:00:01+08:00'},
        {'name':'无精度时刻','start_at':'2026-10-15 11:00:00','end_at':'2026-10-15 13:00:00'},
        {'name':'相对时间','start_date':'2026-10-16','start_precision':'relative','start_estimated':True},
        {'name':'仅日期','start_date':'2026-10-18','start_precision':'day'},
        {'name':'截止未知','start_at':'2026-10-01T00:00:00+08:00'},
        {'name':'异常区间','start_at':'2026-10-16T00:00:00+08:00','end_at':'2026-10-14T00:00:00+08:00'},
        {'name':'刚结束','start_at':'2026-10-14T00:00:00+08:00','end_at':NOW.isoformat()}]
    row=QueryResult(raw,NOW.isoformat(),'ok',False)
    original=event_document(command,{'nte':row},now=NOW)
    expected={item['title'] for section in original['sections'] if section['title']!='公共快照状态' for item in section.get('rows',[])}
    api=QqQueryService(None,None,SimpleNamespace(read=lambda game,cap:row if cap=='events' else QueryResult([],None,'ok',True)),clock=lambda:NOW)
    pictures=[];texts=[]
    for word in (command,'calendar'):
        context={};texts.append(api.query(IDENTITY,word,'nte',image_context=context)['text'])
        pictures.append({**context['render_snapshot'],'next_command':''})
    assert pictures[0]==pictures[1] and pictures[0]['kind']=='calendar'
    assert texts[0]==api.query(IDENTITY,command,'nte')['text']!=texts[1]
    assert all(title in texts[0] for title in expected)
    assert '分期活动 · 阶段 1' in expected
    if command=='recent_events':
        assert '分期活动 · 阶段 2' in expected and '窗口右边界' in expected and '窗口外' not in expected
        # Day precision now has a place in the window; only vague times stay pending.
        assert '仅日期' in expected and '刚结束' in expected and '异常区间' not in expected
    assert json.dumps(raw,ensure_ascii=False).count('display_title')==0


async def test_new_component_images_still_recheck_authorization_after_render():
    query=CachedQuery();query.add('nte','tajiduo','private-account',{'exploration':{'areas':[{'name':'海特洛','current':1,'total':20}]}})
    class Queue:
        renderer=SimpleNamespace(invalidate_account=lambda *args:None)
        async def render(self,scope,result,**kwargs):
            assert result.payload['render_snapshot']['kind']=='areas'
            query.versions['private-account']+=1
            return b'png'
    reply=await service(query,queue=Queue()).query_reply(IDENTITY,'exploration','nte',image_requested=True,budget_seconds=5)
    assert 'image' not in reply and '变更' in reply['text']


@pytest.mark.parametrize('case',['wuwa_roster','endfield_selected'])
async def test_real_character_command_shows_everything_known_on_its_page(case,monkeypatch):
    from PIL import Image
    from playwright.async_api import Page
    from game_assistant.qq.browser_rendering import BrowserRenderer
    from game_assistant.qq.rendering import RenderQueue
    executable,font=os.environ.get('QQ_RENDER_TEST_EXECUTABLE'),os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:pytest.skip('Explicit isolated Chromium/font required')
    texts=[];original=Page.evaluate
    async def evaluate(page,expression,*args,**kwargs):
        value=await original(page,expression,*args,**kwargs)
        if expression=='window.__LONG_RENDER_STATE__':texts.append('\n'.join(await page.locator('.qq-sheet').all_inner_texts()))
        return value
    monkeypatch.setattr(Page,'evaluate',evaluate)
    query=CachedQuery()
    if case=='wuwa_roster':
        query.add('wuthering_waves','kuro','PRIVATE-ACCOUNT',{'roles':[{'role_id':f'char-{i}','name':f'合成共鸣者{i:02}','level':0,'extra':{'total_skill_level':None,'token':'PRIVATE'}} for i in range(21)]})
        command,game,role='roles','wuthering_waves',None
        expected=('合成共鸣者00','合成共鸣者20','0 级')
    elif case=='endfield_selected':
        query.add('endfield','skland','PRIVATE-ACCOUNT',{'account':{'base':{'name':'合成档案','role_id':'PRIVATE'},'operators':[
            {'id':'1','name':'陈千语','level':0,'potential':None,'weapon':{'name':'缓存长剑','level':0,'refine_level':None,'gem':{'name':'合成基质','terms':[{'name':'词条末尾','cost':0}]}},'equipment':[{'name':'合成护甲','level':None}],'skills':[{'name':'合成技能末尾','level':0}]},
            {'id':'2','name':'未选干员'}]}})
        command,game,role='roles','endfield','陈千语'
        expected=('陈千语','缓存长剑','合成护甲','合成技能末尾','词条末尾')
    renderer=BrowserRenderer(executable_path=executable,font_path=font)
    api=service(query,queue=RenderQueue(renderer))
    try:
        reply=await api.query_reply(IDENTITY,command,game,role_name=role,image_requested=True,budget_seconds=10)
        assert 'image' in reply,reply
        raw=base64.b64decode(reply['image'])
        with Image.open(BytesIO(raw)) as image:assert image.width==1080 and 0<image.height<=16000 and len(raw)<=1048576
        assert renderer.last_state['state']=='ready' and renderer.last_state['min_font']>=26
        assert all(text in texts[-1] for text in expected),texts[-1]
        assert not any(text in texts[-1] for text in ('PRIVATE','未选干员','role_id','server_id','来源补充字段'))
        assert all(cap!='role_detail' for _,cap in query.reads)
    finally:await api.aclose()


@pytest.mark.parametrize('case',['nte_empty_realestate'])
async def test_real_basic_command_through_projection_queue_and_browser(case,tmp_path,monkeypatch):
    from PIL import Image
    from playwright.async_api import Page
    from game_assistant.qq.browser_rendering import BrowserRenderer
    from game_assistant.qq.rendering import RenderQueue
    executable,font=os.environ.get('QQ_RENDER_TEST_EXECUTABLE'),os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:pytest.skip('Explicit isolated Chromium/font required')
    texts=[];original=Page.evaluate
    async def evaluate(page,expression,*args,**kwargs):
        value=await original(page,expression,*args,**kwargs)
        if expression=='window.__LONG_RENDER_STATE__':texts.append('\n'.join(await page.locator('.qq-sheet').all_inner_texts()))
        return value
    monkeypatch.setattr(Page,'evaluate',evaluate)
    renderer=BrowserRenderer(executable_path=executable,font_path=font)
    query=CachedQuery()
    # Every command has its own page now: an empty list answers with the picture that says so, not with 0 houses.
    query.add('nte','tajiduo','PRIVATE-ACCOUNT',{'realestate':{'schema_version':1,'entries':[]}})
    api=service(query,queue=RenderQueue(renderer))
    try:
        reply=await api.query_reply(IDENTITY,'realestate','nte',image_requested=True,budget_seconds=10)
        assert 'image' in reply,reply
        raw=base64.b64decode(reply['image'])
        image=Image.open(BytesIO(raw))
        assert image.width==1080 and 0<image.height<=16000 and len(raw)<=1048576
        state=renderer.last_state
        assert state['state']=='ready' and not state['overflow'] and state['layout_issues']==0
        assert '异环' in texts[-1] and '还没有读到房产的数据' in texts[-1],texts
        assert not any(text in texts[-1] for text in ('PRIVATE','role_id','server_id'))
        assert all(cap!='role_detail' for _,cap in query.reads)
        (tmp_path/f'{case}.png').write_bytes(raw)
    finally:await api.aclose()
