import { displayValue, rows } from '../../../endfield-reports.js'
import { percentOf } from '../../../dashboard.js'
import { displayBeijing } from '../../../time.js'

export { displayValue as shown, rows, sourceName as nameOf } from '../../../endfield-reports.js'
/** A source time in Beijing time; 未知 when the source gave none. */
export const timeOf = value => value == null || value === '' ? '未知' : displayBeijing(value)
export const pairOf = value => `${displayValue(value?.current ?? value?.count)} / ${displayValue(value?.total ?? value?.maximum)}`

/** Daily, weekly and pass progress. `done` is only claimed by a complete and current reading. */
export function progressRows(progress, outdated) {
  return rows(progress).map((item, index) => {
    const known = item.remaining != null, done = known && item.remaining === 0
    return { key: item.id || index, label: item.name || item.title || '进度', current: item.cur ?? null, total: item.total ?? null, done: done && !outdated,
      note: !known ? '' : done ? outdated ? '上次读取时已完成' : '已完成' : `${outdated ? '上次读取时' : ''}还需 ${item.remaining}` }
  })
}
/** One sentence about the open tasks. A task the source did not report is never counted as finished. */
export function todoNote({ progress, todos } = {}, outdated) {
  const open = rows(todos)
  if (open.length) return `${outdated ? '上次读取时的' : ''}待办：${open.map(item => `${item.name || '任务'}还需 ${displayValue(item.remaining)}`).join('，')}。`
  const known = new Set(rows(progress).filter(item => ['daily', 'weekly'].includes(item.id) && item.remaining != null).map(item => item.id))
  if (todos == null || !known.size) return '任务进度未知。'
  if (!(known.has('daily') && known.has('weekly'))) return '已同步的任务没有待办，其余进度未知。'
  return outdated ? '上次读取时，每日和每周任务已完成。' : '每日和每周任务已完成。'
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
/** null: the source did not say how many settlements there are. */
export const settlementCount = region => region.settlements_available === false ? null : region.settlements_available === true || rows(region.settlements).length ? rows(region.settlements).length : null
export function couponOf(settlement) {
  const coupon = settlement.coupon || { current: settlement.money, total: settlement.money_max }
  return { current: coupon.current ?? coupon.count ?? null, total: coupon.total ?? coupon.maximum ?? null }
}
export const officersText = settlement => rows(settlement.officers).map(item => item.name || item.id || '未知').join('、') || (settlement.officers_available === true ? '没有派驻' : '未提供')

/** Whole percent of a pair, or null when either side is unknown. */
export const wholePercent = (current, total) => { const percent = percentOf(current, total); return percent == null ? null : Math.round(percent) }
