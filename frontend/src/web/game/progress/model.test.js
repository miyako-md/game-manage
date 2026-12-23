import test from 'node:test'
import assert from 'node:assert/strict'
import { cycleCard, runningEvents, sortCards } from './model.js'

const NOW = Date.parse('2026-12-23T12:00:00+08:00')

test('a card claims only what a current reading of the running cycle proves', () => {
  const say = extra => { const card = cycleCard({ key: 'a', name: '甲', value: 100, total: 100, ...extra }); return [card.status, card.done] }
  assert.deepEqual([{}, { value: 0 }, { current: false }, { value: 60, current: false }, { over: true }, { total: null }, { value: null }].map(say),
    [['做完了', true], ['还差 100', false], ['上次读取时已完成', false], ['上次读取时还差 40', false], ['已可重置，等待同步', false], ['', false], ['', false]])
  assert.deepEqual([{ remain: 2 }, { remain: 0 }, { remain: 0, current: false }].map(extra => say({ value: undefined, total: undefined, ...extra })), [['还剩 2 次', false], ['用完了', true], ['上次读取时已用完', false]])
})

test('the day comes before the week; unknown values take no card, and a period without a limit is only listed', () => {
  const cards = sortCards([{ name: '周', period: '本周', remain: 0 }, { name: '长', value: 3, total: 9 }, { name: '日', period: '今天', value: 0, total: 100 }, { name: '缺', period: '今天', value: null, total: 100 }, { name: '无上限', period: '本周', value: 4 }].map((card, key) => cycleCard({ key, ...card })))
  assert.deepEqual(Object.values(cards).map(list => list.map(card => card.name)), [['日', '周'], ['长', '无上限'], ['缺']])
})

test('only events that run now are shown, the next end first; an end without a clock names its day and an unknown one no time', () => {
  const event = (name, start, end, extra) => ({ name, gameId: 'nte', start_at: start, start_precision: 'minute', end_at: end, end_precision: 'minute', ...extra })
  const events = [
    event('无截止', '2026-12-01T10:00:00+08:00', null, { end_precision: 'unknown' }), event('晚', '2026-12-01T10:00:00+08:00', '2027-01-08T03:59:00+08:00', { end_estimated: true }), event('常驻', '2026-01-01T10:00:00+08:00', null, { permanent: true, end_precision: 'permanent' }),
    event('当日', '2026-12-01T10:00:00+08:00', null, { end_date: '2026-12-25', end_precision: 'day' }), event('早', '2026-12-01T10:00:00+08:00', '2026-12-24T03:59:00+08:00'), event('做完的', '2026-12-01T10:00:00+08:00', '2026-12-24T03:59:00+08:00'),
    event('未开始', '2026-12-28T10:00:00+08:00', '2027-01-08T03:59:00+08:00'), event('已结束', '2026-12-01T10:00:00+08:00', '2026-12-20T03:59:00+08:00'), event('没有日期', null, null), { ...event('别的游戏', '2026-12-01T10:00:00+08:00', '2026-12-24T03:59:00+08:00'), gameId: 'endfield' },
  ]
  const rows = runningEvents(events, 'nte', { markOf: event => ({ done: event.name === '做完的' }) }, NOW)
  assert.deepEqual(rows.map(row => [row.event.name, row.when]), [['早', '明天 03:59 截止'], ['当日', '12/25 当日截止'], ['晚', '预计 1/8 03:59 截止'], ['无截止', ''], ['常驻', '']])
})
