import test from 'node:test'
import assert from 'node:assert/strict'
import '../../test-utils/dom.js'
import { attributes, awakenings, communityView, filterEntries, guideOf, pieceGroups, pityGauge, pityText, residentsOf, rosterStats, staminaView } from './model.js'

const now = Date.parse('2026-12-23T12:00:00+08:00'), at = '2026-12-23T11:50:00+08:00'
const stamina = (payload, extra = {}) => staminaView({ stamina: { payload: { schema_version: 1, ...payload }, fetched_at: at, state: 'ok', ...extra } }, { capabilities: ['stamina'], expired: !!extra.expired, now })

test('stamina is full and the day done only while the reading is current; what is missing stays unknown', () => {
  const full = { current: 240, maximum: 240, daily_activity: 100, weekly_remaining: 0 }
  const fresh = stamina(full)
  assert.deepEqual([fresh.main.state, fresh.rows[1].state, fresh.weekly.value], ['full', '已完成', '0 次'])
  for (const extra of [{ expired: true }, { state: 'error', error: '来源没有响应', fetched_at: '2026-12-22T11:50:00+08:00' }]) {
    const old = stamina(full, extra)
    assert.equal(old.main.state, 'old')
    assert.match(old.rows[1].state, /待更新/); assert.match(old.weekly.state, /待更新/)
  }
  const empty = stamina({ current: null, maximum: 240, city_current: null, city_maximum: 100, daily_activity: null, weekly_remaining: null })
  assert.deepEqual([empty.main.state, empty.rows.map(row => row.known), empty.weekly.value], ['unknown', [false, false], '未提供'])
})

test('community totals with an unknown part are unknown; pools without records are told apart from empty ones', () => {
  const details = [{ item_id: '1076', name: '真红', pity: 62, lucky_type: 3, obtained_at: '2026-12-01T10:00:00+08:00' }, { item_id: 'x', name: '新的', pity: null, lucky_type: 99, obtained_at: '2026-12-09T10:00:00+08:00' }]
  const view = communityView({ pools: [{ name: '甲', total_draws: 80, s_count: 2, guarantee: 90, details }, { name: '乙', total_draws: null, s_count: 0, details: [] }, { name: '丙', total_draws: 5, s_count: null }] })
  assert.deepEqual([view.totalDraws, view.totalS], [null, null])
  assert.equal(communityView({ pools: [{ total_draws: 3 }, { total_draws: 4 }] }).totalDraws, 7)
  assert.deepEqual(view.pools.map(pool => pool.listed), [true, true, false])
  assert.deepEqual(view.pulls.map(row => [row.name, row.pity]), [['新的', null], ['真红', 62]], 'newest first, and a missing count is no zero')
  assert.deepEqual(view.ratings, [{ label: '非', value: 1 }, { label: '没有评价', value: 1 }])
})

test('a pity is exact, a lower bound or unknown, and only an exact one is measured against the rule', () => {
  assert.deepEqual([{ status: 'exact', count: 0 }, { status: 'lower_bound', count: 7 }, { status: 'unknown', count: null }, undefined].map(pityText), ['0 抽', '≥7 抽', '未知', '未知'])
  assert.deepEqual(pityGauge({ status: 'exact', count: 12, hard_pity_remaining: 78 }), { value: 12, max: 90 })
  assert.equal(pityGauge({ status: 'lower_bound', count: 12, hard_pity_remaining: 78 }), null)
  assert.equal(pityGauge({ status: 'exact', count: 12, hard_pity_remaining: null }), null)
})

test('ownership that is not known is its own state; houses are found by resident and furniture', () => {
  const entries = [{ id: '1', name: '海景公寓', owned: true, resident_ids: ['1003', '1999'] }, { id: '2', name: '海景别墅', owned: false, furniture: [{ name: '古董椅' }] }, { id: '3', name: '小屋', owned: null }]
  const names = filter => filterEntries(entries, filter).map(entry => entry.name)
  assert.deepEqual(names({ search: '海景', ownership: 'unowned' }), ['海景别墅'])
  assert.deepEqual(names({ ownership: 'unknown' }), ['小屋'])
  assert.deepEqual([names({ search: '早雾' }), names({ search: '古董椅' })], [['海景公寓'], ['海景别墅']])
  assert.deepEqual(residentsOf(entries[0], []).map(row => row.name), ['早雾', '角色 1999'])
})

test('a guide is never borrowed from another form; the shared page of the protagonist needs its own review', () => {
  const guide = (name, extra) => ({ id: name, name, aliases: [], source_id: 1, ...extra })
  assert.equal(guideOf([guide('早雾')], '1003', []).name, '早雾')
  assert.equal(guideOf([guide('主角·零')], '1046', [{ id: '1046', name: '主角·零' }]), null)
  assert.equal(guideOf([guide('主角·零', { image_review: true, source_id: 560562 })], '1051', []).name, '主角·零')
  // A character newer than the catalog of ids is matched by name, and only when one new post fits.
  const fresh = guide('示例新角色', { discovered: true }), roles = [{ id: '1999', name: '示例新角色' }]
  assert.equal(guideOf([fresh], '1999', roles), fresh)
  assert.equal(guideOf([fresh, { ...fresh, id: 'b' }], '1999', roles), null)
})

test('a character shows its main attributes at zero, folds other zeros, and never an effect text', () => {
  const role = { properties: [{ name: '暴击率', value: '0%' }, { name: '治疗加成', value: '0%' }, { name: '通用伤害增强', value: '10.2%' }], awaken_effects: ['初见端倪：完整的效果说明', 'Effect2', '一整段没有标题也很长的觉醒效果说明'] }
  assert.deepEqual([attributes(role).shown.length, attributes(role).zero.map(row => row.name)], [2, ['治疗加成']])
  assert.deepEqual(awakenings(role), ['初见端倪', '觉醒 2', '觉醒 3'])
  assert.deepEqual(pieceGroups({ core: [null], pie: [{ name: 'a' }, 7] }).map(group => [group.label, group.pieces.length]), [['驱动', 1]])
  assert.deepEqual(rosterStats([{ level: null }, { level: 80, quality: 'S' }]).averageLevel, 80)
})
