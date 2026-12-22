"""Wuwa collaboration pool notices (public posts of 2026-12-21, shortened)."""
import pytest

from game_assistant.sources.public_content import parse_post_events

TIME = '✦活动时间✦\n4.0版本更新后 ~ 2027年2月1日11:59（服务器时间）\n'
RULES = '✦唤取说明✦\n- [浮声沉兵・{name}]归属于【边缘幻梦】主题的【武器联动唤取】。\n- 归属于【武器联动唤取】的活动共享5星保底机制。'
OPENING = '活动期间，5星武器「{name}」，4星武器「异响空灵」、「不归孤军」、「今州守望」唤取概率限时提升！\n'


def post(body, title='#鸣潮# #鸣潮4.0版本#'):
    return dict(id='1', title=title, body='#鸣潮# #鸣潮4.0版本#\n' + body, decision='accepted', reason='ingame',
                published_at='2026-12-21T03:25:00+00:00', url='https://t.bilibili.com/1')


def pools(body):
    return [(e['name'], e['category'], e['start_text'], e['end_at']) for e in parse_post_events(post(body), 'wuthering_waves', '4.0')]


def test_a_titled_weapon_collaboration_pool_is_read():
    body = '「蜃影」武器联动唤取\n' + OPENING.format(name='蜃影') + TIME + RULES.format(name='蜃影')
    assert pools(body) == [('蜃影', '武器联动唤取', '4.0版本更新后', '2027-02-01T11:59:00+08:00')]


def test_a_weapon_pool_without_its_title_line_is_named_after_its_weapon():
    assert pools(OPENING.format(name='碎骨') + TIME + RULES.format(name='碎骨')) == [
        ('碎骨', '武器联动唤取', '4.0版本更新后', '2027-02-01T11:59:00+08:00')]


@pytest.mark.parametrize('body', [
    # No statement which kind of pool it is, or two kinds.
    OPENING.format(name='碎骨') + TIME,
    OPENING.format(name='碎骨') + TIME + '【武器联动唤取】与【武器活动唤取】',
    # A character pool has a name of its own, so the character does not name it.
    '活动期间，5星角色「露西」，4星角色「炽霞」唤取概率限时提升！\n' + TIME + '【角色联动唤取】【武器联动唤取】',
])
def test_an_untitled_pool_is_not_guessed(body):
    assert pools(body) == []


def test_titled_pools_keep_their_single_entry():
    body = '[梦 行于月畔]角色联动唤取\n活动期间，5星角色「露西」唤取概率限时提升！\n' + TIME
    assert [row[:2] for row in pools(body)] == [('梦 行于月畔', '角色联动唤取')]
    body = '「魇欲」武器活动唤取\n' + OPENING.format(name='魇欲') + TIME + '【武器活动唤取】'
    assert [row[:2] for row in pools(body)] == [('魇欲', '武器活动唤取')]
