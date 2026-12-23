"""A picture belongs to an event only with evidence; the shared cover of a version notice is none."""
import json

import pytest

from game_assistant import web_art
from game_assistant.sources import event_pictures as pictures
from game_assistant.sources.public_content import merge_events

A, B, C = ('https://bbs-upload.tajiduo.com/%s.jpeg' % name for name in 'abc')


def event(name, category='限时活动', version='1.6', **extra):
    return dict(name=name, category=category, version=version, start_date='2026-12-17', end_at='2027-01-07T05:59:00+08:00', **extra)


def notice(title, *images, body='', published_at='2026-12-14T04:00:00+00:00', **extra):
    return dict(title=title, body=body, images=list(images), published_at=published_at, **extra)


def test_the_reviewed_list_is_whole_and_only_names_known_places():
    raw = json.loads(pictures.MANIFEST.read_text(encoding='utf-8'))
    assert len(pictures.REVIEWED) == sum(len(source['tiles']) for source in raw['sources'])
    for address in pictures.REVIEWED.values():
        if address.startswith('/api/art/'):
            assert address[9:-5] in web_art.NAMES
        else:
            assert address.split('/')[2] in pictures.OSS | pictures.COS and '?' in address


def test_a_reviewed_picture_holds_for_one_version_only():
    found = pictures.own_pictures(event('环期赠礼'), [], 'nte')
    assert found == ['https://bbs-upload.tajiduo.com/20261215/10100006/VV37KIIV31Q17EJ7M4CSV9SQCH6FLL42.jpeg?imageMogr2/cut/400x156x640x1174/format/webp']
    assert pictures.own_pictures(event('环期赠礼', version='1.7'), [], 'nte') == []
    assert pictures.own_pictures(event('环期赠礼', version='1.7'), [], 'wuthering_waves') == []
    assert 'image/crop,x_58,y_778,w_532,h_254/' in pictures.own_pictures(event('铠影跃升', version='4.0'), [], 'wuthering_waves')[0]


def test_the_list_checked_for_qq_serves_the_site_too():
    row = dict(name='运通全城', version='1.5', start_date='2026-11-05', end_date='2026-12-17')
    assert pictures.own_pictures(row, [], 'nte')[0].endswith('?imageMogr2/cut/861x85x914x1891/format/webp')
    assert pictures.own_pictures({**row, 'end_date': '2026-12-18'}, [], 'nte') == []


@pytest.mark.parametrize('change', [
    {'box': [0, 0, 101, 10]}, {'box': [-1, 0, 10, 10]}, {'box': [0, 0, 10]}, {'art': 'scene-nothing'},
])
def test_one_wrong_entry_disables_the_list(tmp_path, change):
    path = tmp_path / 'art.json'
    source = dict(game='nte', version='1.6', image=A, width=100, height=100, tiles=[{'name': '甲', 'box': [0, 0, 50, 50]}])
    path.write_text(json.dumps({'sources': [source]}), encoding='utf-8')
    assert len(pictures.load_reviewed(path)) == 1
    source['tiles'].append({'name': '乙', **change})
    path.write_text(json.dumps({'sources': [source]}), encoding='utf-8')
    assert pictures.load_reviewed(path) == {}
    source.update(image='https://elsewhere.example/a.jpg', tiles=source['tiles'][:1])
    path.write_text(json.dumps({'sources': [source]}), encoding='utf-8')
    assert pictures.load_reviewed(path) == {}


@pytest.mark.parametrize('title', [
    '《异环》1.6版本「甲」更新公告', '「甲」版本更新说明', '「甲」版本研发通讯', '「甲」新版本导览 版本更新预告', '1.6版本「甲」活动日历现已发布！', '《异环》「甲」停服维护公告', '《异环》「乙」限时活动', '甲现已开启',
])
def test_a_notice_about_something_else_gives_nothing(title):
    assert pictures.notice_picture(event('甲'), notice(title, A), 'nte') is None


def test_a_notice_about_one_event_gives_its_cover():
    assert pictures.notice_picture(event('露营环游记', '盲盒'), notice('《异环》全新盲盒「露营环游记」即将上线', A, B), 'nte') == A
    assert pictures.notice_picture(event('静水奇想', '时装折扣'), notice('妮夏时装 | 静水奇想', A), 'nte') == A
    assert pictures.notice_picture(event('露营环游记', '盲盒'), notice('《异环》全新盲盒「露营环游记」即将上线', 'https://bbs-upload.tajiduo.com/a.gif'), 'nte') is None


def test_names_return_so_time_and_version_must_agree():
    row = event('声弦涤荡')
    title = '[声弦涤荡]声骸材料限时双倍活动'
    assert pictures.notice_picture(row, notice(title, A), 'wuthering_waves') == A
    assert pictures.notice_picture(row, notice(title, A, published_at='2026-10-01T04:00:00+00:00'), 'wuthering_waves') is None
    assert pictures.notice_picture(row, notice(title, A, published_at=None), 'wuthering_waves') is None
    assert pictures.notice_picture(row, notice('1.5版本' + title, A), 'wuthering_waves') is None


def test_a_character_profile_is_not_the_banner():
    row = event('沉溺猩红夜色', '角色活动唤取', '4.0')
    assert pictures.notice_picture(row, notice('共鸣者瞬间 | 沉溺猩红夜色', A), 'wuthering_waves') is None
    assert pictures.notice_picture(row, notice('[沉溺猩红夜色]角色活动唤取', A), 'wuthering_waves') == A
    assert pictures.notice_picture(event('妮夏', '角色卡池'), notice('角色档案介绍丨妮夏', A, body='限定S级角色「妮夏」'), 'nte') is None


def test_boards_are_matched_by_what_the_notice_says_they_give():
    board = notice('「流形理论」限定棋盘即将开启', A, body='可获得当期限定S级角色「妮夏」！同时A级角色「薄荷」')
    arc = notice('「终局特刊」弧盘研募计划即将开启', B, body='可获得限定S级弧盘「e8=Q#」')
    assert pictures.own_pictures(event('妮夏', '角色卡池'), [arc, board], 'nte') == [A]
    assert pictures.own_pictures(event('e8=Q#', '弧盘研募'), [arc, board], 'nte') == [B]
    assert pictures.own_pictures(event('伊洛伊', '角色卡池'), [arc, board], 'nte') == []


def test_a_board_without_a_usable_picture_has_none():
    title, body = '「流形理论」限定棋盘即将开启', '可获得当期限定S级角色「妮夏」'
    for bare in (notice(title, body=body, cover=[A]), notice(title, A.replace('.jpeg', '.gif'), body=body, cover=[A])):
        assert pictures.notice_picture(event('妮夏', '角色卡池'), bare, 'nte') is None


def test_a_return_shows_the_board_then_the_arc_then_the_gifts():
    back = notice('限定S级角色「伊洛伊」即将返场', A, B, C, body='可获得限定S级角色「伊洛伊」和限定S级弧盘「错误的门」！')
    assert pictures.notice_picture(event('伊洛伊', '角色卡池'), back, 'nte') == A
    assert pictures.notice_picture(event('错误的门', '弧盘研募'), back, 'nte') == B
    assert pictures.notice_picture(event('错误的门', '弧盘研募'), {**back, 'images': [A, B]}, 'nte') is None


def test_a_notice_for_two_banners_gives_each_its_own():
    both = notice('「绯红瑰宝」重构寻访1与「赤獠申领」重构申领1开放', A, B, cover=C)
    assert pictures.notice_picture(event('绯红瑰宝', '角色寻访', 'X'), both, 'endfield') == C
    assert pictures.notice_picture(event('赤獠申领', '武器申领', 'X'), both, 'endfield') == B
    assert pictures.notice_picture(event('赤獠申领', '武器申领', 'X'), {**both, 'images': [A]}, 'endfield') is None


def test_the_field_is_added_and_nothing_else_changes():
    rows = [event('静水奇想', '时装折扣', image_urls=[B]), event('潮玩特供', image_urls=[B])]
    changed = pictures.with_own_pictures(rows, [notice('妮夏时装 | 静水奇想', A)], 'nte')
    assert changed == [{**rows[0], 'own_images': [A]}, rows[1]]


def test_a_picture_survives_when_another_source_describes_the_same_event():
    first = event('甲', image_urls=[B], source='bilibili')
    second = event('甲', image_urls=[C], own_images=[A], source='community', source_name='塔吉多官方公告')
    merged = merge_events([first], [second], '1.6')
    assert len(merged) == 1 and merged[0]['own_images'] == [A] and merged[0]['image_urls'] == [B]
    assert 'own_images' not in merge_events([first], [event('甲')], '1.6')[0]
