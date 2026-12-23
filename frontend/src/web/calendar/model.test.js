import test from 'node:test'
import assert from 'node:assert/strict'
import '../test-utils/dom.js'
import { DAY_MS } from '../../calendar.js'
import { calendarEvents, calendarRange, countEvents, dayGroups, emptyReason, endLabel, endTime, feedStates, kindOf, timeLeft, withGeometry } from './model.js'
import { collectCalendarEvents } from '../../calendar.js'

const now = Date.now(), GAMES = [{ game_id: 'wuthering_waves', display_name: '鸣潮' }, { game_id: 'nte', display_name: '异环' }], iso = time => new Date(time).toISOString()
const feed = (payload, extra) => ({ events: { state: 'ok', payload, stale: false, ...extra } })
const view = (payload, mode = 'rolling') => {
  const snapshots = { nte: feed(payload) }, events = calendarEvents({ mode, games: GAMES, snapshots, all: collectCalendarEvents(GAMES, snapshots), game: '', now })
  const range = calendarRange(mode, now, events, now)
  return { range, events: events.map(event => withGeometry(event, range, now)) }
}

test('every kind of deadline keeps its own words', () => {
  const start_at = iso(now - DAY_MS), { events } = view([
    { name: '确切', start_at, end_at: iso(now + 5 * DAY_MS) }, { name: '推算', start_at, end_at: iso(now + 5 * DAY_MS), end_precision: 'estimated' },
    { name: '永久', start_at, permanent: true, end_precision: 'permanent' }, { name: '未知', start_at }, { name: '条件', start_at, end_precision: 'version_end', end_text: '版本更新前' }, { name: '坏日期', start_at, end_at: '2026-99-99' },
  ])
  const labels = Object.fromEntries(events.map(event => [event.name, endLabel(event)]))
  assert.match(labels.确切, /^\d+\/\d+$/); assert.equal(labels.推算, '预计 ' + labels.确切)
  assert.deepEqual([labels.永久, labels.未知, labels.条件, labels.坏日期], ['永久开放', '截止未公布', '条件截止', '日期待核对'])
  assert.match(endTime(events[0]), /\d\d:\d\d$/)
  const titles = dayGroups(events, now).map(group => group.title)
  assert.deepEqual(titles.slice(1), ['截止未公布', '永久开放', '日期待核对'])
})

test('what is left is never made up', () => {
  // A day is a day of the reader's own clock.
  const day = days => new Date(now + days * DAY_MS).toLocaleDateString('sv'), start_at = iso(now - DAY_MS)
  const { events } = view([
    { name: '确切', start_at, end_at: iso(now + 5 * DAY_MS + 60000) }, { name: '推算', start_at, end_at: iso(now + 5 * DAY_MS + 60000), end_precision: 'estimated' }, { name: '当天', start_at, end_date: day(0) }, { name: '只有日期', start_at, end_date: day(3) },
    { name: '永久', start_at, permanent: true, end_precision: 'permanent' }, { name: '未知', start_at, end_text: '分项公告时间待确认' }, { name: '条件', start_at, end_precision: 'version_end', end_text: '版本更新维护前' }, { name: '没有开始', end_at: iso(now + 5 * DAY_MS + 60000) },
    { name: '未开始', start_at: iso(now + 3 * DAY_MS + 60000) }, { name: '结束', start_at: iso(now - 9 * DAY_MS), end_at: iso(now - DAY_MS) }, { name: '无日期' }, { name: '坏日期', start_at, end_at: '2026-99-99' },
  ], 'version')
  assert.deepEqual(Object.fromEntries(events.map(event => [event.name, timeLeft(event, now)])), {
    确切: '剩 5 天', 推算: '预计剩 5 天', 当天: '今天截止', 只有日期: '剩 3 天', 永久: '永久开放', 未知: '截止未公布', 条件: '版本更新维护前截止，时间未定', 没有开始: '剩 5 天，开始时间未公布',
    未开始: '3 天后开始', 结束: '已结束', 无日期: '起止时间未公布', 坏日期: '日期待核对',
  })
})

test('estimated deadlines are not counted as certain ones', () => {
  const { events } = view([{ name: 'a', start_at: iso(now - DAY_MS), end_at: iso(now + DAY_MS) }, { name: 'b', start_at: iso(now - DAY_MS), end_at: iso(now + DAY_MS), end_precision: 'estimated' }, { name: 'c', start_at: iso(now + DAY_MS), end_at: iso(now + 2 * DAY_MS) }])
  assert.deepEqual(countEvents(events, now), { running: 2, soon: 1, maybe: 1, upcoming: 1 })
})

test('one very old, far or permanent event does not squeeze the other days', () => {
  const { range } = view([{ name: 'a', start_at: iso(now - 900 * DAY_MS), end_at: iso(now + 900 * DAY_MS) }, { name: 'b', start_at: iso(now - 2 * DAY_MS), end_at: iso(now + 3 * DAY_MS) }], 'version')
  assert.ok(range.days.length <= 167, `${range.days.length} days`)
  const small = view([{ name: 'a', start_at: iso(now - 400 * DAY_MS), permanent: true, end_precision: 'permanent' }, { name: 'b', start_at: iso(now - 2 * DAY_MS), end_at: iso(now + 20 * DAY_MS) }], 'version')
  assert.ok(small.range.days.length < 30, `${small.range.days.length} days`)
})

test('each empty calendar says why it is empty', () => {
  const states = snapshots => feedStates(GAMES.slice(1), snapshots, {}), reason = (snapshots, filtered = false) => emptyReason({ filtered, states: states(snapshots) })[0]
  assert.equal(reason({ nte: { events: { state: 'never', payload: null } } }), '还没有采集过活动')
  assert.equal(reason({ nte: feed([]) }), '目前没有活动')
  assert.equal(reason({ nte: { events: { state: 'error', payload: null, error: 'x' } } }), '活动来源暂时不可用')
  assert.equal(reason({}), '活动还没有读取')
  assert.equal(reason({ nte: feed([]) }, true), '没有符合筛选的活动')
  assert.equal(emptyReason({ states: feedStates(GAMES.slice(1), {}, { 'nte:events': 'timeout' }) })[0], '活动读取失败')
})

test('old data, a partial failure and a failed request stay distinguishable', () => {
  const row = [{ name: 'a', source: 'community' }]
  const state = (snapshot, errors = {}) => { const [value] = feedStates(GAMES.slice(1), { nte: { events: snapshot } }, errors); return [value.state, value.kept] }
  assert.deepEqual(state({ state: 'ok', payload: row, stale: true }), ['stale', true])
  assert.deepEqual(state({ state: 'error', error: 'x', payload: row }), ['failed', true])
  assert.deepEqual(state({ state: 'error', error: 'x', stale: false, payload: row, source_statuses: { bilibili: { state: 'error' }, community: { state: 'ok' } } }), ['partial', true])
  assert.deepEqual(state({ state: 'error', error: 'x', payload: row }, { 'nte:events': 'x' }), ['read', true])
})

test('a category stays a short label', () => {
  assert.equal(kindOf({ category: '角色活动唤取' }), '角色活动唤取')
  assert.equal(kindOf({ category: '、[示例甲]、[示例乙]角色活动唤取，「示例丙」武器活动唤取限时开启！' }), '角色活动唤取')
  assert.equal(kindOf({ category: '一段没有写明类型的很长的文字' }), '限时活动')
  assert.equal(kindOf({}), '限时活动')
})
