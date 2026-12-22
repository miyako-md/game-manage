import { deepStars, historySubject, levelSeries, seasonDelta, seasonStars } from '../../../wuwa-charts.js'
import { count, list, stamp } from '../../../wuwa-display.js'
import { fieldName, fieldText, isScalar } from './fields.js'

export const PAGE = 50
export const KINDS = [['tower', '跨期深塔'], ['roles', '角色练度变化'], ['role_detail', '完整面板变化']]
export const signed = number => typeof number === 'number' && number > 0 ? `+${number}` : String(number)
const nameOf = (item, names) => item.payload?.name || item.payload?.data?.role?.role_name || item.payload?.role?.role_name || names?.[item.subject] || `角色 ${item.subject}`

/** The differences to the record before, plain values apart from whole parts. Their keys are paths of the source. */
export function changesOf(delta) {
  const all = Object.entries(delta || {}).map(([key, change]) => ({ key, label: fieldName(key), ...change })), plain = change => isScalar(change.before) && isScalar(change.after)
  return { plain: all.filter(plain).map(change => ({ ...change, before: fieldText(change.before), after: fieldText(change.after), change: change.delta == null ? '—' : signed(change.delta) })), nested: all.filter(change => !plain(change)) }
}
/** One line per record: what it is about and what changed since the one before. */
export function historyRows(items, { kind, names }) {
  const series = levelSeries(items)
  return list(items).map(item => {
    const changes = changesOf(item.delta), trend = kind === 'tower' ? null : series.get(historySubject(item)), stars = kind === 'tower' ? deepStars(item.payload) : null
    const summary = [...changes.plain.slice(0, 3).map(change => `${change.label} ${change.before} → ${change.after}`), changes.plain.length > 3 && `另有 ${changes.plain.length - 3} 项数值变化`, changes.nested.length && `${changes.nested.map(change => change.label).slice(0, 3).join('、')}有变化`].filter(Boolean).join('，')
    return { item, changes, first: item.delta == null, trend: trend?.points || null, title: kind === 'tower' ? `${stamp(item.season)} 结束的一期` : nameOf(item, names), summary: item.delta == null ? '首次记录' : summary || '内容有变化', stars }
  })
}
/** Deep-zone stars per season, one bar each; one season alone is no history. */
export const seasonRows = items => { const rows = seasonStars(items); return rows.length > 1 ? rows.map(row => ({ label: `${row.label} 结束`, value: row.value })) : [] }
/** The season now, from the live record, and how it compares with the season before in the archive. */
export function growthFacts({ combat, archive }) {
  const { got, cap } = deepStars(combat?.tower?.data), items = list(archive?.items), change = seasonDelta(items)
  return [['本期深境区', got == null ? '未知' : `${got}${cap == null ? '' : ` / ${cap}`} 星`, change == null ? '' : `比上一期 ${signed(change)} 星`],
    ...(items.length ? [['深塔记录', `${count(archive.total)} 条`, ''], ['最近一条', stamp(items[0].observed_at), ''], ['开始记录', stamp(archive.archive_started_at), '']] : [])]
}
