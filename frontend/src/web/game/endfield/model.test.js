import test from 'node:test'
import assert from 'node:assert/strict'
import { attendanceView } from './attendance.js'
import { catalogueRows, detailsOf, searchRows } from './catalogue.js'
import { cardRows, challengeView } from './challenges.js'
import { equipmentRows, tacticalItem } from './loadout.js'
import { dayCards, officersText, regionShare, settlementCount } from './profile.js'

test('only a complete and current reading finishes a task; an unreported one takes no card', () => {
  const task = (id, cur) => ({ id, name: id, cur, total: 100 }), at = time => Date.parse(`2026-12-${time}:00+08:00`)
  const read = { snapshot: { fetched_at: '2026-12-22T23:00:00+08:00' }, now: at('22T23:30') }
  const { main, missing } = dayCards([task('weekly', 60), task('daily', 100), task('battle_pass', null)], read)
  assert.deepEqual([main.map(card => [card.period, card.status, card.done]), missing.map(card => card.name)], [[['今天', '做完了', true], ['本周', '还差 40', false]], ['battle_pass']])
  assert.deepEqual(dayCards([task('daily', 100), task('weekly', 60)], { ...read, outdated: true }).main.map(card => [card.done, card.status]), [[false, '上次读取时已完成'], [false, '上次读取时还差 40']])
  assert.deepEqual(dayCards([task('daily', 100), task('weekly', 60)], { ...read, now: at('23T05:00') }).main.map(card => [card.done, card.status]), [[false, '上次读取时已完成'], [false, '还差 40']], 'a day ends at 04:00')
  assert.equal(dayCards([task('daily', 100)], { ...read, expired: true }).main[0].done, false)
})

test('the share of a region is a lower bound where counts are missing, and unknown without every total', () => {
  const region = (...pairs) => ({ areas: [{ collections: pairs.map(([current, total], key) => ({ key, current, total })) }] })
  assert.deepEqual([region([1, 3], [2, 3]), region([1, 3], [null, 3]), region([1, 3], [0, null]), region([null, 3]), region([0, 0]), {}].map(regionShare),
    [{ percent: 50, least: false }, { percent: 16, least: true }, ...Array(4).fill({ percent: null, least: false })])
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

test('each kind of challenge keeps its own reading', () => {
  const report = (kind, extra) => ({ schema_version: 1, kind, supported: true, available: true, stale: false, fetched_at: '2026-10-21T01:00:00Z', records: [], honors: [], summary: {}, ...extra })
  const war = stars => ({ payload: { reports: [report('war', { records: stars.map((value, index) => ({ id: index, name: `赛季${index}`, stars: value, weeks: [] })) }), report('monument', { available: false, stale: true, fetched_at: null }), report('crisis', { stale: true })] } })
  assert.deepEqual([challengeView(war([1]), 'monument').failed, challengeView(war([1]), 'monument').available], [true, false])
  assert.deepEqual([challengeView(war([1]), 'crisis').stale, challengeView(war([1]), 'crisis').available], [true, true])
  assert.equal(challengeView(null, 'war').available, false)
  const groups = [{ name: '组', stars: 2, stages: [{ passed: true }, { passed: false }, { passed: null }] }]
  assert.equal(challengeView({ payload: { reports: [report('monument', { records: [{ id: 'm', groups }] })] } }, 'monument').records[0].stages, '已通关 1，未通关 1，状态未知 1')
  const rows = (kind, extra) => cardRows(challengeView({ payload: { reports: [report(kind, extra)] } }, kind), kind)
  assert.deepEqual(rows('monument', { records: [{ id: 'm', name: '碑', groups }] }), [{ name: '碑', text: '已通关 ≥1 关', value: 1, max: 3, cleared: '≥1' }])
  const season = (name, start_at, stars, weeks = []) => ({ id: name, name, start_at, stars, weeks })
  assert.deepEqual(rows('war', { records: [season('旧', '2026-09-01T00:00:00Z', 9), season('新', '2026-10-01T00:00:00Z', null, [{ stars: 2, groups: [{ stages: [{ passed: true }, { passed: false }] }] }])] }).map(row => [row.name, row.note, row.text]), [['新', undefined, null], ['第 1 轮', '已通关 1 / 2 关', '2']], 'the newest season only')
  assert.deepEqual([rows('crisis', { summary: { highest: 0, challenge_count: null } }), rows('crisis', {}), rows('war', {})], [[{ name: '历史最高值', text: '0' }], [], []])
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
