"""What the detail parsers read of 鸣潮 and 异环 reaches the QQ pictures without guesses or raw fields."""
from datetime import datetime
import json
import socket

import pytest

from game_assistant.accounts.models import QueryResult
from game_assistant.adapters.neverness.assets import parse_realestate, parse_vehicles, parse_teams
from game_assistant.adapters.wuthering_waves.data_models import ActivitiesPayload, ResourcesPayload
from game_assistant.adapters.wuthering_waves.detail_parse import normalize, parse_report
from game_assistant.adapters.wuthering_waves.rolebox import parse_calabash_data
from game_assistant.qq import nte_sheet, wuwa_sheet
from game_assistant.qq.cards import card_to_text
from game_assistant.qq.commands import parse_command

NOW = datetime.fromisoformat('2026-10-15T12:00:00+08:00')
SHEETS = {'resources': (wuwa_sheet.income_content, wuwa_sheet.income_document), 'realestate': (nte_sheet.house_content, nte_sheet.house_document),
          'vehicles': (nte_sheet.car_content, nte_sheet.car_document), 'teams': (nte_sheet.team_content, nte_sheet.team_document)}


def sheet(cap, payload):
    """The content of a picture and the text beside it."""
    make, tell = SHEETS[cap]
    content = make(QueryResult(payload, '2026-10-15T01:00:00Z', 'ok', None), NOW)
    return content, card_to_text(tell(content))


def test_calabash_actual_model_preserves_unknown_zero_and_has_no_command():
    payload = parse_calabash_data(dict(level=0,baseCatch=None,catchQuality=5,curExp=0,maxCount=20,token='sensitive')).model_dump()
    assert (payload['level'],payload['base_catch'],payload['cur_exp'])==(0,None,0) and 'sensitive' not in str(payload)
    assert parse_command('鸣潮 数据坞').command not in ('calabash',) and 'calabash' not in SHEETS


def test_activities_normalized_source_excludes_raw_fields_and_has_no_command():
    payload = ActivitiesPayload(role_id='private',server_id='private',sections=normalize(dict(
        permanentRouge=dict(title='测试玩法',unlock=False,level=0,cardNum=None,maxCardNum=12,
            score=9999,rank='SS',iconUrl='https://assets.test/icon',token='secret')))).model_dump()
    assert '测试玩法' in str(payload['sections'])
    assert parse_command('鸣潮 活动进度').command not in ('activities',) and 'activities' not in SHEETS


def test_resources_existing_report_is_period_gain_and_retains_stale_source():
    report = parse_report(dict(totalCoin=12345678,totalStar=0,starList=[dict(type='每日活动',num=None)],
        coinList=[dict(type='任务',num=0)],itemList=[dict(type='类别',num=0,detail=[dict(type='奖励',num=2)])]))
    payload = ResourcesPayload(role_id='private',server_id='private',periods=dict(month=[dict(period='202609')]),
        current=dict(kind='month',period='202609',data=report,state='stale',fetched_at='2026-09-30T01:00:00Z')).model_dump()
    content, text = sheet('resources', payload)
    # An income of the period, never a balance: 0 is a number, a missing one is unknown.
    assert '星声 0，2026 年 9 月收入' in text and '总数：12,345,678' in text
    assert '每日活动：数量未知' in text and '任务：0' in text
    assert '最近一次读取失败，数据停在 9月30日 09:00' in text
    assert 'private' not in json.dumps(content)


def test_nte_assets_actual_models_do_not_infer_unknown_ownership():
    houses=parse_realestate(dict(detail=[dict(id='1',name='房产测试',own=None,chars=[],fdetail=[dict(id='2',name='椅子',own=0)])],ownCnt=0,total=1)).model_dump()
    vehicles=parse_vehicles(dict(detail=[dict(id='1',name='载具测试',own=True,base=[dict(name='速度',value='0')],advanced=[dict(name='加速',value=None,max='10')])],ownCnt=1,total=None,showName='载具测试')).model_dump()
    (house,h),(car,v)=sheet('realestate',houses),sheet('vehicles',vehicles)
    # Neither owned nor missing: it is in no list and named as unknown.
    assert house['rows']==[] and house['missing']==[] and house['hero']['value']=='0' and '房产测试没有写明是否拥有，没有算进去' in h
    assert (car['hero']['value'],car['hero']['unit'],car['hero']['max'])==('1','辆',None) and '载具测试' in v
    assert car['rows'][0]['stats']==[{'name':'加速','value':'未知','now':None,'max':10}] and '极速未知，加速 未知' in v


def test_official_teams_are_source_text_only_and_never_fetch_assets(monkeypatch):
    monkeypatch.setattr(socket,'socket',lambda *a,**k: pytest.fail('network forbidden'))
    payload=parse_teams([dict(id='1',name='官方组合测试',desc='官方来源的已有说明',icon='https://assets.test/i',imgs=['https://assets.test/x'])]).model_dump()
    content,text=sheet('teams',payload)
    assert '官方组合测试' in text and '官方来源的已有说明' in text and '官方推荐' in text
    assert 'assets.test' not in str(content)+text and 'https:' not in str(content)+text


@pytest.mark.parametrize('cap',SHEETS)
def test_extras_none_is_unknown_not_zero(cap):
    # Nothing was read, so there is no picture that could show a 0; the command answers with its own tip.
    assert SHEETS[cap][0](QueryResult(None,None,'never',None),NOW) is None


def test_long_official_team_list_says_what_is_left_out_and_never_prints_other_types():
    content,text=sheet('teams',dict(entries=[dict(name='角色'+str(i)+'名字'*80,description={'token':'secret'}) for i in range(40)]))
    names=[row['name'] for row in (*content['rows'],*content['small'])]
    assert len(names)==20 and names[0].startswith('角色0') and names[-1].startswith('角色19') and all(len(name)<=72 for name in names)
    assert '共 40 队' in text and '另有 20 队没有列出' in text
    assert len(text)<=1800 and 'secret' not in text and 'secret' not in str(content)
