import test from 'node:test'
import assert from 'node:assert/strict'
import '../test-utils/dom.js'
import { DAY_MS } from '../../calendar.js'
import { summaryFor } from '../../dashboard.js'
import { staminaOf } from '../app/stamina.js'
import { deadlineDays, endingSoon, folded, grouped, laneStops, openEvents, stackLabels, stopText, stopWords, summaryOf, timeOf, timetable } from './model.js'
import { calendarEventKey } from '../../calendar-tools.js'

const now = Date.parse('2026-12-23T12:00:00+08:00'), HOUR = 3600000, at = time => new Date(time + 8 * HOUR).toISOString().slice(0, 19) + '+08:00'
const game = { game_id: 'wuthering_waves', display_name: '鸣潮', capabilities: ['stamina', 'progress', 'events'] }
const card = (stamina, more = {}) => {
  const snapshots = { stamina: { payload: stamina, fetched_at: at(now - HOUR), stale: false }, ...more.snapshots }
  return { ...game, snapshots, expired: false, outdated: false, ...more, stamina: staminaOf(summaryFor(game, snapshots), { outdated: !!more.outdated, now }) }
}
const rowsOf = (cards, events = [], tasks = []) => timetable({ cards, events, tasks, now })
const marks = (saved = {}) => ({ markOf: event => saved[calendarEventKey(event)] || {} })
const eventsOf = (payload, saved) => openEvents([game], { wuthering_waves: { events: { payload } } }, marks(saved), now)

test('stamina is full only when the reading is current; an unknown value is no row and never a zero', () => {
  const full = { current: 240, maximum: 240, expected_full_at: at(now - HOUR) }
  assert.deepEqual(rowsOf([card(full)]).map(row => [row.group, row.title]), [['now', '结晶波片已满']])
  const old = card(full, { outdated: true, expired: true })
  assert.deepEqual(rowsOf([old]).map(row => [row.group, row.detail]), [['pending', '上次读取 240 / 240']])
  assert.deepEqual(rowsOf([card({ current: null, maximum: 240 })]), [])
  assert.equal(card(null).stamina.state, 'unknown')
  // Past its expected time a reading is not proof that it is full.
  assert.match(card({ current: 100, maximum: 240, expected_full_at: at(now - HOUR) }).stamina.text, /待确认/)
})

test('progress of an expired authorization is pending and nothing about it is done', () => {
  const progress = { payload: [{ name: '活跃度', cur: 100, total: 100, refresh_at: at(now + 16 * HOUR) }], fetched_at: at(now - HOUR) }
  const [done] = rowsOf([card(null, { snapshots: { progress } })])
  assert.deepEqual([done.group, done.done, done.current], ['day', true, 100])
  const [pending] = rowsOf([card(null, { snapshots: { progress }, expired: true })])
  assert.deepEqual([pending.group, pending.done, pending.current], ['pending', false, undefined])
})

test('a deadline known only by its day has no clock, no countdown and no place on the hour map', () => {
  const [event] = eventsOf([{ name: '补给', category: '签到', start_at: at(now - DAY_MS), end_date: '2026-12-23' }])
  const [row] = rowsOf([], [event])
  assert.deepEqual([row.dayOnly, row.group], [true, 'day'])
  assert.deepEqual(timeOf(row, now), ['12/23', '今天，时刻未公布'])
  assert.equal(stopText(row, now), '补给结束，今天，时刻未公布')
})

test('estimated deadlines are named and counted apart from certain ones; finished marks count nowhere', () => {
  const event = (name, extra) => ({ name, category: '限时活动', start_at: at(now - DAY_MS), end_at: at(now + 2 * DAY_MS), ...extra })
  const payload = [event('确切'), event('推算', { end_precision: 'estimated' }), event('做完')]
  const saved = { [calendarEventKey({ ...payload[2], gameId: game.game_id })]: { done: true } }
  const events = eventsOf(payload, saved)
  assert.deepEqual([endingSoon(events, now).length, endingSoon(events, now, true).length], [1, 1])
  const day = deadlineDays(events, now, 7)[2]
  assert.deepEqual([day.firm, day.soft], [1, 1])
  assert.match(day.text, /1 项结束，1 项预计结束/)
  assert.match(stopText(rowsOf([], events).find(row => row.title === '推算'), now), /预计/)
})

test('ended events disappear, coming ones start, and only the source category makes a banner', () => {
  const events = eventsOf([
    { name: '结束了', category: '限时活动', start_at: at(now - 9 * DAY_MS), end_at: at(now - HOUR) },
    { name: '专属武器试炼', category: '限时活动', start_at: at(now + DAY_MS * 2), end_at: at(now + 9 * DAY_MS) },
    { name: '角色池', category: '角色活动唤取', start_at: at(now - DAY_MS), end_at: at(now + 9 * DAY_MS) },
  ])
  const rows = rowsOf([], events)
  assert.deepEqual(rows.map(row => [row.title, row.kind, row.starts, row.group]), [['专属武器试炼', '活动', true, 'week'], ['角色池', '卡池', false, 'later']])
})

test('own tasks return at their reset; priority goes first and finished rows last', () => {
  const tasks = [{ id: 'a', name: '每日', daily: true }, { id: 'b', name: '优先', daily: true, priority: true }, { id: 'c', name: '每周', daily: false }]
  const rows = rowsOf([], [], tasks)
  assert.deepEqual(rows.map(row => timeOf(row, now)[0]), ['04:00', '04:00', '12/28'])
  rows.find(row => row.title === '优先').done = true
  assert.deepEqual(grouped(rows).map(entry => entry.rows.map(row => row.title)), [['每日', '优先'], ['每周']])
})

test('only now and the next day stand open; later groups and finished progress are counted, own tasks stay', () => {
  const event = (name, days) => ({ name, category: '限时活动', start_at: at(now - DAY_MS), end_at: at(now + days * DAY_MS) })
  const progress = { payload: [{ name: '活跃度', cur: 100, total: 100, refresh_at: at(now + 16 * HOUR) }], fetched_at: at(now - HOUR) }
  const rows = rowsOf([card(null, { snapshots: { progress } })], eventsOf([event('今晚', 0.5), event('后天', 2), event('下月', 30)]), [{ id: 'a', name: '自己的', daily: true, checked: null }])
  rows.find(row => row.title === '自己的').done = true
  const { near, later } = folded(rows)
  assert.deepEqual(near.map(entry => [entry.group, entry.rows.map(row => row.title)]), [['day', ['今晚', '自己的']]])
  assert.deepEqual(later.map(entry => [entry.label, entry.rows.length]), [['7 天内', 1], ['之后', 1], ['已完成', 1]])
})

test('a stop names the event and its time; estimates stand apart and a day without a clock has no place on the hours', () => {
  const event = (name, hours, extra) => ({ name, category: '限时活动', start_at: at(now - DAY_MS), end_at: at(now + hours * HOUR), ...extra })
  const events = eventsOf([event('甲', 3), event('乙', 3), event('丙', 10), event('推算', 10, { end_precision: 'estimated' }), event('只有日期', 0, { end_at: null, end_date: '2026-12-23' })])
  const words = (length, gap) => laneStops(rowsOf([], events), { now, length, gap }).map(stop => { const { when, what } = stopWords(stop, length); return `${when} ${what}` })
  assert.deepEqual(words(DAY_MS, 2), ['15:00 2 项截止', '22:00 丙截止', '预计 22:00 推算截止'])
  assert.deepEqual(words(7 * DAY_MS, 0.1), ['12/23 2 项截止', '12/23 丙截止', '预计 12/23 推算截止', '12/23 只有日期截止'])
})

test('stops drawn as one at different times say 起; finished and past ones are left out', () => {
  const row = (title, minutes, more) => ({ id: title, title, kind: '活动', group: 'day', at: now + minutes * 60000, ends: true, event: {}, ...more })
  const [stop, ...rest] = laneStops([row('甲', 60), row('乙', 70), row('做完', 65, { done: true }), row('过去', -5)], { now, length: DAY_MS, gap: 2 })
  assert.equal(rest.length, 0)
  assert.deepEqual(stopWords(stop, DAY_MS), { when: '13:00 起', what: '2 项截止' })
})

test('labels never touch: the next line takes what has no room, and the last one is left without a label', () => {
  assert.deepEqual(stackLabels([{ left: 0, right: 100 }, { left: 90, right: 160 }, { left: 101, right: 150 }, { left: 95, right: 120 }], 2), [0, 1, 0, -1])
})

test('a notice does not repeat its title as its summary', () => {
  assert.equal(summaryOf({ title: '维护说明', excerpt: '维护说明 本次更新预计四小时。' }), '本次更新预计四小时。')
  assert.equal(summaryOf({ title: '维护说明', excerpt: '维护说明的补充。' }), '维护说明的补充。')
  assert.deepEqual([summaryOf({ title: '维护说明', excerpt: '维护说明' }), summaryOf(null)], ['', ''])
})
