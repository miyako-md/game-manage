"""Long cached challenge reports retain all independently timed categories."""
from copy import deepcopy
from datetime import datetime

import pytest

from game_assistant.endfield_challenges import build_challenge_report
from game_assistant.qq.browser_rendering import validate_snapshot
from game_assistant.qq.cards import card_to_text
from game_assistant.qq.endfield_sheet import challenge_content, challenge_document
from tests.test_qq_endfield_challenges import setup, synthetic_challenges
from tests.test_qq_unified_queries import IDENTITY, service, no_external_network

NOW=datetime.fromisoformat('2026-10-14T20:00:00+08:00')
QUERY_NOW=datetime.fromisoformat('2026-10-15T12:00:00+08:00')


def stress_challenges(*, all_categories=False):
    values=synthetic_challenges()
    season=values['war']['records'][0]
    week=deepcopy(season['weeks'][0])
    season['weeks']=[{**deepcopy(week),'id':f'w{i}','name':f'第 {i+1} 周'} for i in range(40)]
    if all_categories:
        record=values['monument']['records'][0]
        values['monument']['records']=[{**deepcopy(record),'id':f'm{i}','name':f'合成丰碑 {i+1}'} for i in range(40)]
        values['crisis']['records']=[{'id':f'r{i}','name':f'合成危机 {i+1}','score':i,'isPass':False} for i in range(40)]
    return values


def query_picture(tmp_path, values):
    query,scope,grant=setup(values=deepcopy(values))
    context={};reply=service(query,clock=lambda:QUERY_NOW).query(IDENTITY,'combat','endfield',image_context=context)
    assert query.refreshes==[] and query.reads==[(scope,'combat')]
    assert validate_snapshot(context['render_snapshot'])==context['render_snapshot'] and len(reply['text'])<=1800
    return context['render_snapshot']['display_data'],reply['text']


def listed_count(content):
    return next(row['value'] for row in content['crisis']['figures'] if row['label']=='记录')


def test_normal_report_preserves_every_detail_and_exact_counts(tmp_path):
    values=synthetic_challenges();before=deepcopy(values)
    content,text=query_picture(tmp_path,values)
    assert values==before
    assert [week['name'] for week in content['war']['weeks']]==['第一周'] and content['war']['honors']=='合成荣誉 0 星'
    assert [stage['state'] for stage in content['war']['weeks'][0]['groups'][0]['stages']]==['done','open','unknown']
    assert [row['name'] for row in content['monument']['records']]==['合成丰碑']
    assert listed_count(content)=='2' and [row['value'] for row in content['crisis']['rows']]==['0','未知']
    assert '没有列出' not in text and '更早的' not in text and '挑战次数：未知' in text and '历史最高：0' in text


def test_forty_war_weeks_keep_later_categories_and_times(tmp_path):
    content,text=query_picture(tmp_path,stress_challenges())
    assert len(content['war']['weeks'])==4 and '另有 36 周没有列出' in text
    assert content['war']['honors'] and len(content['monument']['records'])==1 and len(content['crisis']['rows'])==2
    # Each kind keeps its own time; the failed one says when its data is from.
    assert [content[kind]['text'] for kind in ('war','monument','crisis')]==['10月14日 的数据','10月14日 10:30 的数据','10月14日 的数据']
    assert '影拓丰碑最近一次读取失败，显示的是旧数据' in text and '历史最高：0' in text and '挑战次数：未知' in text


def test_three_large_categories_receive_details_without_losing_summary_fields(tmp_path):
    content,text=query_picture(tmp_path,stress_challenges(all_categories=True))
    assert (len(content['war']['weeks']),len(content['monument']['records']),len(content['crisis']['rows']))==(4,3,3)
    assert listed_count(content)=='40'
    for words in ('只列影拓丰碑最近 3 期，更早的 37 期','只列危机合约最近 3 轮，更早的 37 轮','另有 36 周没有列出','影拓丰碑，','危机合约，','战争回响，'):assert words in text


def test_large_single_group_list_says_how_many_are_left_out(tmp_path):
    values=synthetic_challenges();record=values['monument']['records'][0]
    record['groups']=[{**deepcopy(record['groups'][0]),'name':'关卡组 '+str(index+1)} for index in range(100)]
    content,text=query_picture(tmp_path,values)
    monument=content['monument']['records']
    assert len(monument)==1 and len(monument[0]['groups'])==6 and '另有 94 组关卡没有列出' in ''.join(content['notes'])
    # What passed is counted over all hundred groups, not over the six that are shown.
    assert monument[0]['unit']=='至少通关 100 关' and listed_count(content)=='2'


def test_failed_unknown_and_successful_empty_stay_distinct():
    values=stress_challenges()
    values['monument'].update(fetched_at=None,stale=True,records=[])
    values['crisis']['records']=[]
    content=challenge_content([build_challenge_report(value) for value in values.values()],NOW)
    text=card_to_text(challenge_document(content))
    assert content['monument']['missing']=='影拓丰碑读取失败' and content['monument']['records']==[]
    assert content['crisis']['missing']=='' and listed_count(content)=='0'
    assert '状态：影拓丰碑读取失败' in text and '暂无通关记录' not in text
    assert '历史最高：0' in text and '挑战次数：未知' in text


def test_long_titles_are_cut_and_the_text_stays_complete(tmp_path):
    values=stress_challenges(all_categories=True)
    for value in values.values():
        for record in value['records']:
            record['name']='合成极长标题'*20
            for week in record.get('weeks',[]):
                week['name']='合成极长周次'*20
                for group in week['groups']:group['name']='合成极长关卡'*20
    content,text=query_picture(tmp_path,values)
    assert all(kind in text for kind in ('危机合约，','影拓丰碑，','战争回响，'))
    names=[row['name'] for row in (*content['war']['weeks'],*content['monument']['records'],*content['crisis']['rows'])]
    assert len(names)==10 and all(len(name)<=60 for name in names)


@pytest.mark.parametrize('value,missing', [
    ({'kind':'war'}, '还没有读到战争回响的数据'),
    ({'kind':'war','fetched_at':'2026-10-17T00:00:00Z','supported':False}, '来源不提供战争回响的数据'),
    ({'kind':'war','fetched_at':'2026-10-17T00:00:00Z','records':[]}, '没有战争回响的记录'),
])
def test_empty_challenge_list_only_describes_what_was_read(value,missing):
    others=synthetic_challenges()
    reports=[build_challenge_report(value),*(build_challenge_report(others[kind]) for kind in ('monument','crisis'))]
    content=challenge_content(reports,NOW);text=card_to_text(challenge_document(content))
    assert content['war']['missing']==missing and content['hero']['title']=='战争回响' and missing in text
    assert '暂无通关记录' not in text
