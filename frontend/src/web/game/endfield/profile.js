import { displayValue, rows } from '../../../endfield-reports.js'
import { percentOf } from '../../../dashboard.js'
import { displayBeijing } from '../../../time.js'
import { dailyTasks } from '../../../overview-data.js'
import { cycleCard, sortCards } from '../progress/model.js'

export { displayValue as shown, rows, sourceName as nameOf } from '../../../endfield-reports.js'
/** A source time in Beijing time; 未知 when the source gave none. */
export const timeOf = value => value == null || value === '' ? '未知' : displayBeijing(value)
export function pairOf(value) {
  const current = value?.current ?? value?.count, total = value?.total ?? value?.maximum
  return current == null && total == null ? '未知' : `${displayValue(current)} / ${displayValue(total)}`
}

/** Daily, weekly and pass progress as cards. 做完了 is only claimed by a complete reading of the day that runs now. */
export function dayCards(progress, { snapshot, outdated, expired, now }) {
  const tasks = dailyTasks([{ game_id: 'endfield' }], { endfield: { progress: { ...snapshot, payload: { schema_version: 1, items: progress } } } }, now)
  const current = id => !outdated && !expired && !tasks.find(task => task.key === `endfield:${id}`)?.pending
  return sortCards(rows(progress).map((item, index) => cycleCard({
    key: item.id || index, name: item.name || item.title || '进度', period: { daily: '今天', weekly: '本周' }[item.id], value: item.cur, total: item.total, current: current(item.id) })))
}

// --- Regions -----------------------------------------------------------------------------------
const COLLECTIONS = [['puzzles', '醚质'], ['chests', '宝箱'], ['equipment_chests', '装备制造模板'], ['pieces', '维修灵感点'], ['blackboxes', '协议采录桩']]
/** What can be collected in one area; profiles saved by older versions keep the counts beside each other. */
export function collectionsOf(area) {
  if (Array.isArray(area.collections)) return area.collections
  return COLLECTIONS.map(([key, label]) => ({ key, label, current: area[key]?.count, total: area[key]?.total }))
}
export const areasOf = region => rows(region.areas || region.levels).map((area, index) => ({ key: area.id || index, name: area.name || '未命名区域', items: collectionsOf(area) }))
/** The kinds that appear in any area, in the source's order: the columns of the table. */
export function collectionKinds(areas) {
  const kinds = new Map()
  for (const area of areas) for (const item of area.items) if (!kinds.has(item.key)) kinds.set(item.key, item.label)
  return [...kinds].map(([key, label]) => ({ key, label }))
}
/**
 * How much of a region is collected, in percent. Without every total there is no share. Where only some
 * counts are missing the known ones still give a lower bound, and `least` says so.
 */
export function regionShare(region) {
  const items = areasOf(region).flatMap(area => rows(area.items)), known = items.filter(item => Number.isFinite(item.current)), total = items.reduce((sum, item) => sum + (item.total ?? NaN), 0)
  if (!known.length || !(total > 0)) return { percent: null, least: false }
  return { percent: Math.floor(Math.min(1, known.reduce((sum, item) => sum + item.current, 0) / total) * 100), least: known.length < items.length }
}
/** null: the source did not say how many settlements there are. */
export const settlementCount = region => region.settlements_available === false ? null : region.settlements_available === true || rows(region.settlements).length ? rows(region.settlements).length : null
export function couponOf(settlement) {
  const coupon = settlement.coupon || { current: settlement.money, total: settlement.money_max }
  return { current: coupon.current ?? coupon.count ?? null, total: coupon.total ?? coupon.maximum ?? null }
}
export const officersText = settlement => rows(settlement.officers).map(item => item.name || item.id || '未知').join('、') || (settlement.officers_available === true ? '没有派驻' : '未提供')

/** Whole percent of a pair, or null when either side is unknown. */
export const wholePercent = (current, total) => { const percent = percentOf(current, total); return percent == null ? null : Math.round(percent) }
