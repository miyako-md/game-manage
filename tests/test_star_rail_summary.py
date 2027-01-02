"""Logged-out labels were checked on both public pages. All role data is synthetic."""
import json
from pathlib import Path
import unicodedata

import pytest

from game_assistant.star_rail_summary import SummaryError, _name, parse_summary


CN = """跃迁记录统计
数据更新预计存在1~2小时延迟
跃迁统计说明
最近获取5星汇总（最多15个）
无5星获取记录
角色活动跃迁
光锥活动跃迁
Fate[UBW]角色跃迁
Fate[UBW]光锥跃迁
群星跃迁
始发跃迁
跃迁次数统计
仅展示近3个游戏版本的跃迁次数
最近3个版本无跃迁记录
5星获取记录
可查看最近12个月的获取记录
无5星获取记录
1"""

EN = """Warp Records Statistics
The data has an expected delay of 1-2 hours.
Warp Statistics Details
Recently Acquired 5-Stars (Max 15)
No 5-Star acquisition record
Character Event Warp
Light Cone Event Warp
Fate[UBW] Character Warp
Fate[UBW] Light Cone Warp
Stellar Warp
Departure Warp
Warp Count Statistics
Only displays the number of Warps from the past 3 game versions.
No Warp records in the past 3 versions
5-Star Acquisition Records
You can view acquisition records from the past 12 months.
No 5-Star acquisition record
1"""


@pytest.mark.parametrize('text', [CN, EN, '短信登录\n密码登录', 'Log In', '账号登录\n' + CN])
def test_unsigned_page_never_turns_into_empty_history(text):
    with pytest.raises(SummaryError) as exc:
        parse_summary(text, '100000001')
    assert exc.value.reason == 'login'


@pytest.mark.parametrize('text', [CN, EN])
def test_expected_uid_is_a_check_never_a_source_of_identity(text):
    with pytest.raises(SummaryError) as exc:
        parse_summary(text + '\nUID: 200000001', '100000001')
    assert exc.value.reason == 'mismatch'
    with pytest.raises(SummaryError) as exc:
        parse_summary('UID 200000001\n' + text + '\nUID: 100000001', '100000001')
    assert exc.value.reason == 'mismatch'


@pytest.mark.parametrize('text', [
    None, {}, ' ', 'private', 'UID: 123456789\nnot a stats page',
    pytest.param('a' * 70000, id='oversized'),
    'UID: 123456789\n' + CN.replace('5星获取记录\n可查看', ''),
])
def test_unknown_pages_do_not_echo_any_text(text):
    with pytest.raises(SummaryError) as exc:
        parse_summary(text)
    assert exc.value.reason == 'unsupported'
    assert 'private' not in str(exc.value)
    assert '123456789' not in str(exc.value)


def cn_stats(details='已跃迁\n16\n白厄\n77\n黄泉\n24', recent='白厄\n黄泉'):
    page = CN.replace('无5星获取记录', recent, 1).replace('无5星获取记录\n1', details + '\n1')
    return 'UID：100000001\n' + page


def test_one_confirmed_active_pool_never_turns_into_six_histories():
    data = parse_summary(cn_stats(), '100000001', '角色活动跃迁')
    assert data == {
        'uid': '100000001',
        'pools': [{'label': '角色活动跃迁', 'pity': 16, 'records': [
            {'name': '白厄', 'count': 77}, {'name': '黄泉', 'count': 24},
        ]}],
        'recent': [{'name': '白厄'}, {'name': '黄泉'}],
    }
    assert parse_summary(cn_stats())['pools'] == []


@pytest.mark.parametrize('label', ['角色活动跃迁', '光锥活动跃迁', '群星跃迁', '始发跃迁',
                                   'Fate[UBW]角色跃迁', 'Fate[UBW]光锥跃迁'])
def test_period_counts_never_become_pity(label):
    text = cn_stats('已跃迁：0 次').replace('最近3个版本无跃迁记录', '132\n40\n89')
    if label.startswith('Fate'):
        text = text.replace('12个月', '24个月')
    assert parse_summary(text, pool_label=label)['pools'] == [{'label': label, 'pity': 0, 'records': []}]
    no_data = CN.replace('12个月', '24个月') if label.startswith('Fate') else CN
    empty = parse_summary('UID 100000001\n' + no_data, pool_label=label)
    assert empty['pools'][0]['pity'] is None and not empty['recent']


def test_global_titles_and_localized_pity_have_common_output_labels():
    text = EN.replace('No 5-Star acquisition record', 'Saber\nArcher', 1)
    text = text.replace('No 5-Star acquisition record', 'Warps Made\n28\nArcher\n65 Warps')
    text = text.replace('12 months', '24 months') + '\nUID: 600000001'
    result = parse_summary(text, '600000001', 'Fate[UBW] Character Warp')
    assert result == {
        'uid': '600000001',
        'recent': [{'name': 'Saber'}, {'name': 'Archer'}],
        'pools': [{'label': 'Fate[UBW]角色跃迁', 'pity': 28, 'records': [{'name': 'Archer', 'count': 65}]}],
    }


@pytest.mark.parametrize('label, count', [('角色活动跃迁', 90), ('光锥活动跃迁', 80), ('始发跃迁', 50)])
def test_only_completed_intervals_may_reach_their_guarantee(label, count):
    with pytest.raises(SummaryError):
        parse_summary(cn_stats(f'已跃迁\n{count}'), pool_label=label)
    text = cn_stats(f'已跃迁\n{count - 1}\n白厄\n{count}')
    pool = parse_summary(text, pool_label=label)['pools'][0]
    assert pool['pity'] == count - 1
    assert pool['records'] == [{'name': '白厄', 'count': count}]


@pytest.mark.parametrize('text', ['登录', '请重新登录', '验证码', 'Sign in', 'Log In'])
def test_login_required_even_when_stale_previous_role_is_still_visible(text):
    with pytest.raises(SummaryError) as exc:
        parse_summary(cn_stats() + '\n' + text, '100000001', '角色活动跃迁')
    assert exc.value.reason == 'login'


def test_signed_in_menu_option_is_not_a_login_prompt():
    data = parse_summary('退出登录\n' + cn_stats(), '100000001', '角色活动跃迁')
    assert data['uid'] == '100000001'


def test_only_display_fields_leave_the_page_not_account_names_or_unknown_text():
    page = cn_stats('已跃迁\n51\n白厄\n83\npassword: private\n66\nSecret\n18',
                    '白厄\nhttps://private.invalid\nCookie\nSecret\nTOKEN\n####')
    result = parse_summary('session_id=private\n' + page, pool_label='角色活动跃迁')
    assert result['pools'] == [{'label': '角色活动跃迁', 'pity': 51, 'records': [{'name': '白厄', 'count': 83}]}]
    assert result['recent'] == [{'name': '白厄'}]
    assert 'private' not in json.dumps(result).lower()


@pytest.mark.parametrize('bad', [
    '已跃迁\n90', '已跃迁\n-1', '已跃迁\n9\n已跃迁\n9', '预估48抽', '已跃迁\n12.5',
    '已跃迁\n', '已跃迁\n0\n无5星获取记录', '未知新版式', '已跃迁\n100000001',
])
def test_unknown_or_ambiguous_counts_are_not_returned(bad):
    with pytest.raises(SummaryError) as exc:
        parse_summary(cn_stats(bad), pool_label='角色活动跃迁')
    assert exc.value.reason == 'unsupported'


@pytest.mark.parametrize('text, label', [
    (cn_stats(), '未知池'),
    (cn_stats(), 'private'),
    (cn_stats().replace('UID：100000001', 'UID: 10****001'), '角色活动跃迁'),
    (cn_stats().replace('UID：100000001', '匿名用户'), '角色活动跃迁'),
    (cn_stats().replace('群星跃迁', '联动未知'), '角色活动跃迁'),
    (cn_stats().replace('群星跃迁', '光锥活动跃迁'), '角色活动跃迁'),
    (cn_stats().replace('5星获取记录', '新版布局'), '角色活动跃迁'),
    (cn_stats().replace('12个月', '100个月'), '角色活动跃迁'),
    (cn_stats().replace('12个月', '24个月'), '角色活动跃迁'),
    (cn_stats(), 'Fate[UBW]光锥跃迁'),
    (cn_stats(recent='白厄\n' * 16), '角色活动跃迁'),
    (cn_stats(), None),
])
def test_fail_closed_if_identity_labels_or_format_change(text, label):
    with pytest.raises(SummaryError) as exc:
        parse_summary(text, '100000001', label)
    assert exc.value.reason == 'unsupported'
    assert 'private' not in str(exc.value)


def test_every_published_item_name_is_accepted():
    art = json.loads((Path(__file__).parents[1] / 'frontend/src/archive-rail-art.json').read_text('utf-8'))
    assert len(art['avatars']) > 200
    assert [name for name in art['avatars'] if not _name(unicodedata.normalize('NFKC', name))] == []


@pytest.mark.parametrize('name', [
    'Dr. Ratio', 'Topaz & Numby', 'Dan Heng • Imbibitor Lunae', 'I Shall Be My Own Sword', 'A Grounded Ascent',
    'Night on the Milky Way', 'Time Waits for No One', 'Worrisome, Blissful', 'Sailing Towards a Second Life',
    'Ninjutsu Inscription: Dazzling Evilbreaker', 'Dance at Sunset', 'Silver Wolf LV.999', 'In the Name of the World',
    "But the Battle Isn't Over", 'If Time Were a Flower', 'Life Should Be Cast to Flames', 'Brighter Than the Sun',
])
def test_global_five_star_names_keep_their_counts(name):
    page = EN.replace('No 5-Star acquisition record', name, 1)
    page = page.replace('No 5-Star acquisition record', f'Warps Made\n28\n{name}\n65 Warps') + '\nUID: 600000001'
    result = parse_summary(page, '600000001', 'Character Event Warp')
    assert result['recent'] == [{'name': name}]
    assert result['pools'][0]['records'] == [{'name': name, 'count': 65}]


@pytest.mark.parametrize('value', [
    'https://private.invalid', 'private.invalid', 'Example.com', 'Password: Abc', 'Nickname: Abc', 'Token & Abc',
    'owner@example.invalid', 'Abc123', 'LV.999', 'A', '预估48抽', '第3次', '昵称「某人」', '白厄77', '2026年', '•', '★', 'a name',
    'Api Key: Abc', 'Abc=Def', 'Abc/Def', '白厄/黄泉', 'Name ' * 12,
])
def test_wider_punctuation_still_rejects_labels_counters_and_private_text(value):
    assert not _name(value)
