import test from 'node:test'
import assert from 'node:assert/strict'
import '../test-utils/dom.js'
import { DAY_MS, addBrowserDays, browserCalendarDaysRange, browserDayStart } from '../../calendar.js'
import { withGeometry } from './model.js'
import { foldLane, placeEvent, planLane } from './plan.js'

const now = browserDayStart(Date.now()) + DAY_MS / 2, iso = days => new Date(now + days * DAY_MS).toISOString()
const range = browserCalendarDaysRange(addBrowserDays(now, -20), addBrowserDays(now, 25)), options = { range, now, day: 26, art: 96 }, total = 45 * 26, today = 20.5 * 26
const event = (name, start, end, extra) => { const row = { name, start_at: start == null ? undefined : iso(start), end_at: end == null ? undefined : iso(end), ...extra }; return withGeometry({ ...row, estimated: row.end_precision === 'estimated' }, range, now) }
const place = (...values) => { const bar = placeEvent(event(...values), options); return { ...bar, from: Math.round(bar.left + bar.barLeft), to: Math.round(bar.left + bar.barLeft + bar.barWidth) } }

test('a bar covers its days, and a name goes beside a bar too short for it', () => {
  const long = place('示例活动', -10, 5)
  assert.deepEqual([long.from, long.to, long.side, long.cutStart, long.cutEnd, long.fade], [Math.round(today - 260), Math.round(today + 130), 'in', false, false, null])
  const short = place('名字很长的一天活动', -1, 0.5)
  assert.equal(short.side, 'right'); assert.ok(short.width > short.barWidth + 100)
  const last = place('名字很长的一天活动', 23, 24)
  assert.equal(last.side, 'left'); assert.ok(last.left + last.width <= total)
})

test('one known end, a permanent event and one beyond the days on show', () => {
  const open = place('没有公布截止', -5, null)
  assert.ok(open.cutEnd && open.to > today && open.fade < open.barWidth, 'it fades out after today')
  const forGood = place('永久', -90, null, { permanent: true, end_precision: 'permanent' })
  assert.deepEqual([forGood.from, forGood.to, forGood.cutStart, forGood.cutEnd, forGood.fade], [0, total, true, true, null])
  const ends = place('只有截止', null, 6)
  assert.deepEqual([ends.to, ends.cutStart, ends.pad > 0], [Math.round(today + 156), true, true], 'it fades in')
  for (const [start, end] of [[-90, -70], [60, 70]]) { const bar = place('很远的活动', start, end); assert.ok(bar.from >= 0 && bar.to <= total && bar.barWidth >= 6) }
})

test('events that never meet share a row; none is lost, whether folded or not', () => {
  const events = [event('下半卡池', 1, 20), event('上半卡池', -19, -8), event('本周', -7, 2), ...Array.from({ length: 9 }, (_, index) => event('长期' + index, -6, 10 + index)), event('无日期', null, null), event('坏日期', 5, 2)]
  const lane = planLane(events, options), names = rows => rows.flat().map(bar => bar.event.name)
  assert.ok(lane.rows.length < 12, `${lane.rows.length} rows`)
  assert.deepEqual([...names(lane.rows), ...lane.loose.map(event => event.name)].sort(), events.map(event => event.name).sort())
  for (const row of lane.rows) row.reduce((before, bar) => { assert.ok(!before || bar.left >= before.left + before.width); return bar }, null)
  assert.ok(names([lane.rows[0]]).includes('本周'), 'what ends first is on top')
  const folded = foldLane(lane, 4)
  assert.equal(folded.rows.length, 4)
  assert.equal(names(folded.rows).length + folded.hidden, events.length)
  assert.deepEqual(foldLane(lane, 40), { rows: lane.rows, loose: lane.loose, hidden: 0 })
})

test('what surely ends within three days is never folded away', () => {
  const lane = planLane([...Array.from({ length: 7 }, (_, index) => event('快结束' + index, -9, 1 + index / 10)), event('推算', -9, 2, { end_precision: 'estimated' }), event('还早甲', -9, 12), event('还早乙', -9, 13)], options), folded = foldLane(lane, 4)
  assert.deepEqual([folded.rows.length, folded.hidden], [7, 3])
})
