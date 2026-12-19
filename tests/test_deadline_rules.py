from datetime import datetime, timezone

import pytest

from game_assistant.sources.deadline_rules import resolve_deadlines


NOW = datetime(2026, 12, 19, tzinfo=timezone.utc)
OPEN = dict(name='限时', start_date='2026-11-25', end_precision='version_end', end_text='下版本更新维护前')
END = '2027-01-07T04:00:00+08:00'


@pytest.mark.parametrize('game', ['nte', 'endfield', 'wuthering_waves'])
def test_official_boundary_only_for_linked_entries(game):
    meta = dict(id='1.6', end_at=END, end_precision='minute')
    rows = [dict(OPEN), dict(OPEN, end_at=END), dict(OPEN, version='1.5'),
            dict(name='未知'), dict(OPEN, permanent=True), dict(OPEN, end_date='2027-01-02')]
    result = resolve_deadlines(game, rows, meta, [], NOW)
    assert result[0]['end_at'] == END and result[0]['end_precision'] == 'version_end'
    assert result[0]['end_text'] == OPEN['end_text'] and not result[0].get('end_estimated')
    assert result[1:] == rows[1:]
    assert 'end_at' not in rows[0]


def test_endfield_supply_is_a_projection_and_overridden_by_named_patch_notice():
    rows = [dict(OPEN), dict(name='理智补给', end_at='2026-12-16T04:00:00+08:00'),
            dict(name='理智补给', end_at=END)]
    def read(articles, items=rows):
        return resolve_deadlines('endfield', items, {'id': '旧'}, articles, NOW)[0]
    assert read([], rows[:2]) == OPEN
    assert read([])['end_at'] == END and read([])['end_estimated']
    assert '理智补给' in read([])['end_basis']
    notice = dict(title='「新」版本更新维护预告', body='维护时间：2027/01/07 06:00 - 2027/01/07 12:00')
    exact = read([notice])
    assert exact['end_at'] == '2027-01-07T06:00:00+08:00'
    assert not exact.get('end_estimated')
    assert read([dict(notice, source_stale=True)])['end_estimated']


def test_day_only_conflict_or_unpublished_boundaries_do_not_invent_midnight():
    meta = dict(id='1.6', start_date='2026-12-17', end_at='2027-01-28', end_precision='day')
    notice = dict(title='1.7版本更新公告', body='更新维护时间：2027年1月28日06:00')
    shifted = dict(notice, body='更新维护时间：2027年1月28日07:00')
    future = dict(notice, published_at='2027-01-22T06:00:00+08:00')
    for articles in ([], [notice, shifted], [future]):
        assert resolve_deadlines('nte', [OPEN], meta, articles, NOW) == [OPEN]


def test_calendar_history_requires_two_observed_intervals_and_ignores_ordinary_maintenance():
    meta = dict(id='1.6', start_date='2026-12-17')
    history = [dict(title=f'{v}版本更新公告', body=f'更新维护时间：2026年{day}06:00')
               for v, day in [('1.4', '9月24日'), ('1.5', '11月5日'), ('1.6', '12月17日')]]
    history.append(dict(title='停服维护公告', body='维护时间：2026年12月24日06:00'))
    def read(items):
        return resolve_deadlines('nte', [dict(OPEN, start_date='2026-12-17')], meta, items, NOW)[0]
    assert not read(history[1:]).get('end_at')
    result = read(history)
    assert result['end_at'] == '2027-01-28T06:00:00+08:00'
    assert result['end_estimated'] and result['end_precision'] == 'estimated'
    assert not read(history + [dict(title='1.7版本更新公告', body='更新维护时间：2027年1月28日06:00')]).get('end_estimated')


def test_linked_pools_only_count_distinct_explicit_permitted_rounds():
    weapon = dict(name='武器', end_precision='dependent', end_text='于3次「特许寻访」后结束',
                  time_text='于3次「特许寻访」后结束（从「一」起计算）')
    def pool(name, day):
        return dict(name=name, category='角色寻访', start_date=f'2026-12-{day:02d}',
                    end_at=f'2026-12-{day+5:02d}T11:59:00+08:00')
    rows = [weapon, pool('一', 1), pool('二', 7), pool('特别', 13), pool('二', 7)]
    article = dict(title='「旧」版本更新说明', body='1.「一」特许寻访\n2.「二」特许寻访\n3.「特别」特殊寻访\n4.「三」特许寻访')
    def read(items):
        return resolve_deadlines('endfield', items, {}, [article], NOW)[0]
    assert read(rows) == weapon
    assert read(rows + [pool('三', 19)])['end_at'] == pool('三', 19)['end_at']
    assert read([dict(weapon, time_text=''), *rows[1:], pool('三', 19)])['end_precision'] == 'dependent'
    direct = dict(weapon, end_text='于「特别」特殊寻访后结束', time_text='')
    assert read([direct, *rows[1:]])['end_at'] == pool('特别', 13)['end_at']
