import { historySubject, levelSeries } from '../../../wuwa-charts.js'
import { list } from '../../../wuwa-display.js'
import { fieldName, fieldText, isScalar } from './fields.js'

export const PAGE = 50
export const KINDS = [['roles', '角色练度变化'], ['role_detail', '完整面板变化']]
export const signed = number => typeof number === 'number' && number > 0 ? `+${number}` : String(number)
const nameOf = (item, names) => item.payload?.name || item.payload?.data?.role?.role_name || item.payload?.role?.role_name || names?.[item.subject] || `角色 ${item.subject}`

/** The differences to the record before, plain values apart from whole parts. Their keys are paths of the source. */
export function changesOf(delta) {
  const all = Object.entries(delta || {}).map(([key, change]) => ({ key, label: fieldName(key), ...change })), plain = change => isScalar(change.before) && isScalar(change.after)
  return { plain: all.filter(plain).map(change => ({ ...change, before: fieldText(change.before), after: fieldText(change.after), change: change.delta == null ? '—' : signed(change.delta) })), nested: all.filter(change => !plain(change)) }
}
/** One line per record: what it is about and what changed since the one before. */
export function historyRows(items, { names } = {}) {
  const series = levelSeries(items)
  return list(items).map(item => {
    const changes = changesOf(item.delta), trend = series.get(historySubject(item))
    const summary = [...changes.plain.slice(0, 3).map(change => `${change.label} ${change.before} → ${change.after}`), changes.plain.length > 3 && `另有 ${changes.plain.length - 3} 项数值变化`, changes.nested.length && `${changes.nested.map(change => change.label).slice(0, 3).join('、')}有变化`].filter(Boolean).join('，')
    return { item, changes, first: item.delta == null, trend: trend?.points || null, title: nameOf(item, names), summary: item.delta == null ? '首次记录' : summary || '内容有变化' }
  })
}
