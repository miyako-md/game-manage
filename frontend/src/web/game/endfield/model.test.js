import test from 'node:test'
import assert from 'node:assert/strict'
import { attendanceView } from './attendance.js'
import { catalogueRows, detailsOf, searchRows } from './catalogue.js'
import { challengeView } from './challenges.js'
import { equipmentRows, tacticalItem } from './loadout.js'
import { officersText, progressRows, settlementCount, todoNote } from './profile.js'

test('only a complete and current reading finishes a task; an unreported one is unknown', () => {
  const task = (id, cur, remaining) => ({ id, name: id, cur, total: 100, remaining })
  const [daily, weekly] = progressRows([task('daily', 100, 0), task('weekly', null, null)], false)
  assert.deepEqual([daily.done, daily.note, weekly.done, weekly.note, weekly.current], [true, '已完成', false, '', null])
  assert.deepEqual(progressRows([task('daily', 100, 0)], true).map(row => [row.done, row.note]), [[false, '上次读取时已完成']])
  assert.equal(todoNote({ progress: [task('daily', null, null)], todos: [] }), '任务进度未知。')
  assert.match(todoNote({ progress: [task('daily', 100, 0)], todos: [] }), /其余进度未知/)
  assert.equal(todoNote({ progress: [task('daily', 100, 0), task('weekly', 100, 0)], todos: [] }), '每日和每周任务已完成。')
  assert.match(todoNote({ progress: [task('daily', 60, 40)], todos: [task('daily', 60, 40)] }), /daily还需 40/)
})

test('an empty list is a fact only when the source says so', () => {
  assert.equal(settlementCount({ settlements: [], settlements_available: false }), null)
  assert.equal(settlementCount({ settlements: [] }), null)
  assert.equal(settlementCount({ settlements: [], settlements_available: true }), 0)
  assert.deepEqual([officersText({ officers: [], officers_available: true }), officersText({ officers: [] })], ['没有派驻', '未提供'])
})

test('attendance counts complete observations only, and an old answer does not speak about today', () => {
  const days = (...done) => done.map((value, index) => ({ day: index + 1, done: value })), read = { status: 'unsigned', calendar: days(true, true, false, false), updated_at: '2026-10-15T00:00:00Z' }
  assert.deepEqual([attendanceView(read).title, attendanceView(read).count.total, attendanceView(read).today], ['今天还没签到', 2, 2])
  assert.deepEqual([attendanceView(read, '读取失败').title, attendanceView(read, '读取失败').today], ['上次读取时未签到', -1])
  assert.deepEqual(attendanceView({ status: 'signed', calendar: days(true, null) }).count, { known: 1, total: null })
  assert.equal(attendanceView(null, '首次失败').observed, false)
  // The cloud wraps the answer; its own observation time stays apart from the read time.
  const wrapped = attendanceView({ payload: read, fetched_at: '2026-10-16T00:00:00Z' })
  assert.deepEqual([wrapped.data.updated_at, wrapped.data.fetched_at], ['2026-10-15T00:00:00Z', '2026-10-16T00:00:00Z'])
})

test('each kind of challenge keeps its own reading; bars need enough numbers', () => {
  const report = (kind, extra) => ({ schema_version: 1, kind, supported: true, available: true, stale: false, fetched_at: '2026-10-21T01:00:00Z', records: [], honors: [], summary: {}, ...extra })
  const war = stars => ({ payload: { reports: [report('war', { records: stars.map((value, index) => ({ id: index, name: `赛季${index}`, stars: value, weeks: [] })) }), report('monument', { available: false, stale: true, fetched_at: null }), report('crisis', { stale: true })] } })
  assert.deepEqual(challengeView(war([20, 10, 0, null]), 'war').records.map(record => record.bar), [100, 50, 0, null])
  assert.deepEqual(challengeView(war([20, 10]), 'war').records.map(record => record.bar), [null, null])
  assert.deepEqual([challengeView(war([1]), 'monument').failed, challengeView(war([1]), 'monument').available], [true, false])
  assert.deepEqual([challengeView(war([1]), 'crisis').stale, challengeView(war([1]), 'crisis').available], [true, true])
  assert.equal(challengeView(null, 'war').available, false)
  const groups = [{ name: '组', stars: 2, stages: [{ passed: true }, { passed: false }, { passed: null }] }]
  assert.equal(challengeView({ payload: { reports: [report('monument', { records: [{ id: 'm', groups }] })] } }, 'monument').records[0].stages, '已通关 1，未通关 1，状态未知 1')
})

test('a missing slot stays unknown, and effect texts lose only the verified colour markers', () => {
  const slots = equipmentRows({ equipment: [{ slot: 'armEquip', name: '手套' }, { name: '旧记录' }] })
  assert.deepEqual(slots.map(slot => [slot.label, slot.item?.name ?? null]), [['护甲', null], ['护手', '手套'], ['配件一', null], ['配件二', null], ['来源没有标明槽位', '旧记录']])
  const item = tacticalItem({ name: ' ', rarity: 0, active_effect: '恢复 <@ba.vup>{heal:0%}</>；<@tips.red>未知</>', passive_effect: { text: '不可猜测' } })
  assert.deepEqual([item.name, item.rarity, item.effects, item.hasParameters], ['名称未提供', 0, [['主动效果', '恢复 {heal:0%}；<@tips.red>未知</>']], true])
  assert.equal(tacticalItem(undefined), null)
})

test('the catalogue lists each material once and searches names and numbers', () => {
  const rows = catalogueRows('materials', { materials: { a: { id: 'a', name: '矿石' }, b: { id: 'b', name: '作战记录' } }, charExpMaterials: { b: { id: 'b', name: '作战记录', exp: 0 } } })
  assert.deepEqual(rows.map(row => row.id), ['a', 'b'])
  assert.deepEqual([searchRows(rows, ' 矿 ').length, searchRows(rows, 'B').length, searchRows(rows, '没有').length], [1, 1, 0])
  assert.deepEqual(detailsOf('materials', { id: 'c', exp: 0, startLevel: 1, maxLevel: null }), [['编号', 'c'], ['经验', 0], ['适用等级', '1 至 未知']])
})
