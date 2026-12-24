"""Endfield commands use the complete, scoped shared Vue display contract."""
from copy import deepcopy
from datetime import datetime
import json
import re
import pytest

from game_assistant.accounts.models import QueryResult
from game_assistant.qq.render_snapshot import game_panel, game_snapshot
from game_assistant.qq.browser_rendering import validate_snapshot
from game_assistant.qq.rendering import RenderingUnavailable
from tests.test_qq_unified_queries import CachedQuery, IDENTITY, service, no_external_network
from tests.test_qq_endfield_reports import synthetic_account, synthetic_gacha
from tests.test_qq_endfield_challenges import setup, stored, synthetic_challenges

NOW = datetime.fromisoformat('2026-10-15T12:00:00+08:00')

def medals(count):
    return {'count':count,'medals':[{'level':1,'achievementData':{'id':f'PRIVATE_MEDAL_{i}','name':f'奖章{i}','cateName':f'类别{i//2}'}} for i in range(count)]}


@pytest.mark.parametrize('command,kind', [('exploration','regions'),('ship','ship'),('honor','medals')])
def test_profile_commands_send_only_what_is_shown_and_zero_without_scope_identifiers(command, kind):
    query=CachedQuery();payload=synthetic_account(35);payload['achievements']=medals(34);payload['availability']['honor']=True
    payload['base']['role_id']='123456789';payload['uid']='PRIVATE_SOURCE_ID';payload['token']='PRIVATE_TOKEN'
    query.add('endfield','skland','scope-account',{'account':payload},role='internal-role-uuid')
    context={};service(query).query(IDENTITY,command,'endfield',image_context=context)
    snapshot=context['render_snapshot'];assert snapshot['kind']==kind
    data=snapshot['display_data'];text=json.dumps(data,ensure_ascii=False)
    if kind=='regions':assert data['hero']['value']=='28' and data['rows'][0]['sums'][1]=={'value':'0','total':'/ 8'}
    elif kind=='ship':
        assert (data['hero']['value'],data['hero']['label'])==('1','心情偏低') and data['rooms'][0]['people'][0]['value']=='0%'
        assert '1200' not in text and '8500' not in text
    else:assert data['hero']['value']=='34' and len(data['rows'])==16 and data['more']=='其余 18 枚没有列出。'
    for private in ('PRIVATE_','123456789','char_0','internal-role','domain01','settlement01','room01','area01'):assert private not in json.dumps(snapshot)
    assert context['grants'][0][0].role_id=='internal-role-uuid'
    assert validate_snapshot(snapshot)==snapshot


def test_regions_picture_keeps_all_collection_labels_and_zero():
    query=CachedQuery();query.add('endfield','skland','scope-account',{'account':synthetic_account(3)})
    context={};service(query).query(IDENTITY,'exploration','endfield',image_context=context)
    rows=context['render_snapshot']['display_data']['rows']
    assert [(row['name'],len(row['bases'])) for row in rows]==[('四号谷地',1),('武陵',0)]
    assert rows[0]['kinds']==['宝箱','醚质','协议采录桩','装备制造模板','维修灵感点']
    # What is left to find: 0 of 8 leaves 8, 6 of 6 is complete, a missing number stays unknown.
    assert rows[0]['areas'][0]['cells']==['12','8','未知','未知','收齐']


def test_named_operator_detail_forwards_existing_cache_and_independent_time(tmp_path):
    from tests.test_qq_endfield_cached_details import fixture
    query,scope,grant,bundle,scoped=fixture(tmp_path)
    context={};service(query).query(IDENTITY,'roles','endfield',role_name='佩丽卡',image_context=context)
    assert context['render_snapshot']['kind']=='role'
    data=context['render_snapshot']['display_data']
    assert data['entry']['weapon']['name']=='已观测详情武器'
    assert data['observed']=={'fetched_at':'2026-10-14T00:00:00Z','state':'ok','stale':False} and 'c1' not in json.dumps(data)
    assert query.refreshes==[] and not bundle.private_root.exists()


def test_all_challenge_categories_are_shown_with_independent_times(tmp_path):
    values=synthetic_challenges();week=values['war']['records'][0]['weeks'][0]
    values['war']['records'][0]['weeks']=[{**deepcopy(week),'name':f'周次{i}'} for i in range(40)]
    query,scope,grant=setup(values=values)
    context={};service(query).query(IDENTITY,'combat','endfield',image_context=context)
    snapshot=context['render_snapshot'];data=snapshot['display_data'];assert snapshot['kind']=='challenges'
    assert [week['name'] for week in data['war']['weeks']]==[f'周次{i}' for i in range(4)] and '另有 36 周没有列出' in ''.join(data['notes'])
    assert [data[kind]['text'] for kind in ('war','monument','crisis')]==['10月14日 的数据','10月14日 10:30 的数据','10月14日 的数据']
    assert '影拓丰碑最近一次读取失败' in ''.join(data['notes']) and data['crisis']['figures'][0]['value']=='0'
    assert 'RAW_ERROR_MUST_NOT_LEAK' not in json.dumps(data)


def test_gacha_keeps_all_seventeen_returned_pools_and_history_rows():
    query=CachedQuery();payload=synthetic_gacha();payload['schema_version']=1;sample=payload['pools'][0]
    payload['pools']=[{**deepcopy(sample),'key':f'pool-{i}','label':f'合成池{i}'} for i in range(17)]
    query.add('endfield','hypergryph','scope-account',{'gacha':payload})
    context={};service(query).query(IDENTITY,'gacha','endfield',image_context=context)
    snapshot=context['render_snapshot'];content=snapshot['display_data']
    assert snapshot['kind']=='pulls' and [pool['name'] for pool in content['pools']]==[f'合成池{i}' for i in range(17)]
    # Fifteen of the 51 are listed, newest first; the others are counted instead of vanishing.
    assert len(content['rows'])==15 and content['more']=='更早的 36 个没有列出' and {row['when'] for row in content['rows']}=={'10月14日'}


def test_report_maps_keep_only_bounded_business_counts_and_validator_rejects_unknown_map_keys():
    payload={'report':{'schema_version':1,'training':{'summary':{'rarity_counts':{'6':0,'token':9,'1000':1},'phase_counts':{'0':0,'3':4,'-1':5}}}}}
    row=QueryResult(payload,NOW.isoformat(),'ok',None)
    panel=game_panel('endfield','skland','roles',row)
    summary=panel['snapshot']['payload']['report']['training']['summary']
    assert summary=={'rarity_counts':{'6':0},'phase_counts':{'0':0,'3':4}}
    snapshot=game_snapshot([panel],NOW)
    snapshot['display_data']['panels'][0]['snapshot']['payload']['report']['training']['summary']['rarity_counts']['unexpected']=1
    with pytest.raises(RenderingUnavailable):validate_snapshot(snapshot)


def test_noncredential_roster_identifiers_survive_text_sanitization_for_exact_joins():
    identity='123456789abcdef0123456789abcdef0'
    row=QueryResult({'operators':[{'id':identity,'char_id':'chr_0001_sample','name':'合成干员'}]},NOW.isoformat(),'ok',None)
    data=game_panel('endfield','skland','roles',row)['snapshot']['payload']
    assert data['operators'][0]['id']==identity


@pytest.mark.parametrize('command,role_name',[('roster',None),('exploration',None),('ship',None),('honor',None),('roles','佩丽卡'),('roles_icon','佩丽卡'),('combat',None),('gacha',None)])
async def test_real_internal_route_queue_and_browser_reuse_shared_complete_endfield_views(tmp_path,monkeypatch,command,role_name):
    import os
    from io import BytesIO
    import httpx
    from PIL import Image
    from playwright.async_api import Page
    from game_assistant.cloud_app import create_cloud_app
    from game_assistant.config import Settings
    from game_assistant.identity.models import Principal
    from game_assistant.qq.client import InternalQqClient
    from game_assistant.qq.models import QqIdentity,InboundMessage
    from tests.test_qq_endfield_cached_details import fixture
    executable=os.environ.get('QQ_RENDER_TEST_EXECUTABLE');font=os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:pytest.skip('Real shared rendering requires QQ_RENDER_TEST_EXECUTABLE and QQ_RENDER_TEST_FONT')
    query,scope,grant,bundle,scoped=fixture(tmp_path)
    skill_icon='https://web.hycdn.cn/public/fixture-skill.png'
    if command=='roles_icon':
        scoped._service._operator_cache['c1']['operator']['skills'][0]['icon_url']=skill_icon
    payload=synthetic_account(35);payload['operators'][0].update(id='c1',name='佩丽卡');payload['operators'][1]['name']='祀'
    payload['achievements']=medals(34);payload['availability']['honor']=True
    query.data[('sk','account')]=QueryResult(payload,NOW.isoformat(),'ok',None)
    gacha=synthetic_gacha();gacha['schema_version']=1;sample=gacha['pools'][0]
    gacha['pools']=[{**deepcopy(sample),'key':f'pool-{i}','label':f'合成池{i}'} for i in range(17)]
    query.add('endfield','hypergryph','hg',{'gacha':gacha})
    query.accounts.describe=lambda checked:{**query.describe(checked),'game':'endfield','provider':'skland' if checked.account_id=='sk' else 'hypergryph','grant_id':grant['id'] if checked.account_id=='sk' else 'grant-hg'}
    query.data[('sk','combat')]=QueryResult(stored(),NOW.isoformat(),'ok',None)
    app=create_cloud_app(Settings(cloud_db_path=str(tmp_path/'cloud.db'),cloud_allowed_origins=['https://cloud.example'],qq_app_id='app',qq_service_token='fixture-service',qq_images_enabled=True,qq_image_font_path=font,qq_browser_render_executable_path=executable,qq_browser_render_dist_path=os.environ.get('QQ_RENDER_TEST_DIST', '')),start_scheduler=False)
    svc=app.state.qq_query;svc.query_service=query;query.accounts._listeners.append(svc.invalidate)
    if command=='roles_icon':
        output=BytesIO();Image.new('RGB',(54,54),'#437b75').save(output,'PNG')
        svc.asset_cache._store(svc.asset_cache.register_url(skill_icon),output.getvalue())
    identity=QqIdentity('app','group','fixture-group','fixture-sender')
    with svc.bindings.store.connect(write=True) as db:db.execute("INSERT INTO users(user_id,username,password_hash) VALUES('u','fixture','fixture')")
    svc.bindings.redeem_link_code(identity,svc.bindings.create_link_code(Principal('u',False))['code'],'fixture-binding')
    renderer=svc.render_queue.renderer
    root='.qq-sheet'  # every command of 终末地 has the redesigned page
    captured=[];original=Page.evaluate
    async def evaluate(page,expression,*args,**kwargs):
        value=await original(page,expression,*args,**kwargs)
        if expression=='window.__LONG_RENDER_STATE__':
            captured.append({'state':value,'text':'\n'.join(await page.locator(root).all_inner_texts()),
                'sheet_count':await page.locator(root).count(),
                'forbidden_requests':list(renderer._a_forbidden),
                'layout':await original(page,"""() => {
                    const box = element => {
                        const rect = element.getBoundingClientRect();
                        return {x:rect.x,y:rect.y,right:rect.right,bottom:rect.bottom,width:rect.width,height:rect.height};
                    };
                    return {
                        headings:[...document.querySelectorAll('.qq-sheet h2')].map(element => element.firstElementChild.nextSibling.textContent.trim()),
                        tiles:[document.querySelectorAll('.qq-sheet .rc > .tile').length,document.querySelectorAll('.qq-sheet .rs > .rw').length],
                        levels:[...document.querySelectorAll('.qq-sheet .sk > div')].map(element => ({
                            images:element.querySelectorAll('img').length,level:element.querySelector('.num').innerText,name:element.querySelector('p').innerText})),
                        pulls:{pools:[...document.querySelectorAll('.qq-sheet .go.dr p b')].map(element => element.innerText),tiles:document.querySelectorAll('.qq-sheet .rc > .tile').length,
                            rows:[...document.querySelectorAll('.qq-sheet .rl > div')].map(element => ({value:element.querySelector('.v').innerText.replace(/\\s+/g,''),unknown:element.querySelector('.bar').classList.contains('un'),width:element.querySelector('.bar').getBoundingClientRect().width}))},
                        regions:[...document.querySelectorAll('.qq-sheet table.tb')].map(element => [element.querySelectorAll('tr').length,element.querySelectorAll('tr:last-child td').length]),
                        people:[...document.querySelectorAll('.qq-sheet .op > div')].map(element => [element.classList.contains('low'),element.querySelector('h4').innerText.replace(/\\s+/g,' ')]),
                        medals:[document.querySelectorAll('.qq-sheet .cat > div').length,document.querySelectorAll('.qq-sheet .md > div').length],
                        stages:[...document.querySelectorAll('.qq-sheet .d3 > span')].map(element => element.className),
                    };
                }""")})
        return value
    monkeypatch.setattr(Page,'evaluate',evaluate)
    svc.asset_cache.prefetch=__import__('unittest.mock',fromlist=['AsyncMock']).AsyncMock()
    http=httpx.AsyncClient(transport=httpx.ASGITransport(app=app,client=('127.0.0.1',1234)))
    internal=InternalQqClient('http://127.0.0.1:8020','fixture-service',internal_host='cloud.example',http=http,images_enabled=True)
    try:
        from datetime import timedelta,timezone
        now=datetime.now(timezone.utc)
        raw='终末地 干员 佩丽卡' if role_name else {'roster':'终末地 角色','exploration':'终末地 探索','ship':'终末地 帝江号','honor':'终末地 光荣之路','combat':'终末地 挑战','gacha':'终末地 寻访战报'}[command]
        reply=await internal.execute(InboundMessage(identity,'synthetic-once',raw,now.isoformat(),(now+timedelta(minutes=5)).isoformat()))
        # Synthetic-only diagnostics are captured before the rejected page is
        # recycled. A text fallback must still fail the image contract.
        diagnostic={'command':command,'reply_type':type(reply).__name__,
            'reply_text':getattr(reply,'text',reply),'state':renderer.last_state,
            'capture':captured[-1] if captured else None}
        (tmp_path/'a-render-diagnostic.json').write_text(json.dumps(diagnostic,ensure_ascii=False,indent=2),encoding='utf-8')
        assert getattr(reply,'image',None) is not None,json.dumps(diagnostic,ensure_ascii=False)
        assert renderer.template=='a' and captured[-1]['sheet_count']==1
        with Image.open(BytesIO(reply.image)) as picture:
            assert picture.width==1080 and 0<picture.height<=16000
            assert picture.width*picture.height<=renderer.max_pixels
            assert (picture.width,picture.height)==(renderer.last_state['width'],renderer.last_state['height'])
        assert len(reply.image)<=min(renderer.max_bytes,internal.max_image_bytes)
        state=renderer.last_state
        assert state['state']=='ready' and not state['overflow'] and state['layout_issues']==0 and state['bad_names']==0
        assert not captured[-1]['forbidden_requests']
        text=captured[-1]['text']
        layout=captured[-1]['layout']
        if command=='roster':
            assert '合成干员34' in text and '35 名干员' in text
            # The six highest are large, all others follow small: nobody is left out.
            assert layout['tiles']==[6,29]
        # The eight largest categories and the rest together, then the sixteen newest medals.
        elif command=='honor':
            assert layout['medals']==[9,16] and '奖章0' in text and '奖章15' in text and '奖章16' not in text
            assert '其余分类' in text and '其余 18 枚没有列出' in text
        elif command=='gacha':
            assert all(f'合成池{i}' in text for i in range(17)) and '更早的 36 个没有列出' in text
            pulls=captured[-1]['layout']['pulls']
            assert pulls['pools']==[f'合成池{i}' for i in range(17)] and (pulls['tiles'],len(pulls['rows']))==(3,12)
            # The newest is 58 exact in every pool; its bar has no limit to be measured against here.
            assert all(row['value']=='58抽' and row['unknown'] and row['width']>=200 for row in pulls['rows'])
            assert text.count('至少已垫')==17 and '10月14日' in text
        elif command=='combat':
            assert layout['headings'][:3]==['战争回响','影拓丰碑','危机合约'] and '合成荣誉 0 星' in text
            assert layout['stages']==['y','','u']*2
            assert '10月14日 10:30 的数据' in text and '影拓丰碑最近一次读取失败，显示的是旧数据' in text
        elif command in ('roles','roles_icon'):
            assert '已观测详情武器' in text and '佩丽卡' in text and '已观测详情战技' in text
            assert [(row['images'],row['name']) for row in layout['levels']]==[(int(command=='roles_icon'),'已观测详情战技')]
            assert layout['headings'][:2]==['武器和技能','装备']
        elif command=='ship':
            assert [low for low,_ in layout['people']]==[True,False,False] and '0%' in layout['people'][0][1]
            assert '信赖未知' in text and '没有安排干员' in text and '心情原始值' not in text
        elif command=='exploration':
            flat=''.join(text.split())
            assert '四号谷地' in text and '武陵' in text
            assert all(label in flat for label in ('宝箱','醚质','协议采录桩','装备制造模板','维修灵感点'))
            # One region has a table (head, one area, the sum), the other only says that nothing is known.
            assert layout['regions']==[[3,6]] and '来源没有给出各区域的收集数量' in text
            assert '枢纽区据点' in text and '12,500/30,000' in flat
        assert len(renderer._browser.contexts)==1 and renderer._a_context is renderer._browser.contexts[0]
        assert await renderer._a_page.locator('#app').inner_html()=='' and renderer._a_images=={}
        assert query.refreshes==[]
    finally:
        await http.aclose();await svc.aclose();scoped.close()
        assert renderer._browser is None and renderer._a_context is None and renderer._a_page is None
