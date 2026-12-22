import test from 'node:test'
import assert from 'node:assert/strict'
import '../test-utils/dom.js'
import { DAY_MS } from '../../calendar.js'
import { summaryFor } from '../../dashboard.js'
import { staminaOf } from '../app/stamina.js'
import { deadlineDays, endingSoon, grouped, openEvents, stopText, timeOf, timetable } from './model.js'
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
