import { sourceShares } from '../../../wuwa-charts.js'
import { list, sourceDateTime } from '../../../wuwa-display.js'

export const REPORTS = [['week', '周'], ['month', '月'], ['version', '版本']]
export const periodKey = period => period ? `${period.kind}:${period.period}` : ''
/** A month is written YYYYMM. Other periods keep the wording of the source unless their form is known. */
export function periodName(kind, period) {
  const text = String(period ?? ''), month = kind === 'month' && /^(\d{4})(0[1-9]|1[0-2])$/.exec(text)
  if (month) return `${month[1]} 年 ${Number(month[2])} 月`
  if (kind === 'version' && /^\d+\.\d+$/.test(text)) return `${text} 版本`
  return `${REPORTS.find(([id]) => id === kind)?.[1] || '未知'}周期 ${text || '未知'}`
}
/** [{ kind, label, periods: [{ kind, period, title, key }] }]; a kind without periods stays, so the reader sees that there are none. */
export const periodGroups = payload => REPORTS.map(([kind, label]) => ({ kind, label: `${label}报告`, periods: list(payload?.periods?.[kind]).filter(row => row.period != null).map(row => ({ ...row, kind, title: row.title || periodName(kind, row.period), key: `${kind}:${row.period}` })) }))
export const dateText = value => sourceDateTime(value) ?? value

export function currencies(data) {
  return [['coin', '贝币', 'coin_list'], ['star', '星声', 'star_list']].map(([key, name, sources]) => ({ key, name, total: data?.[`total_${key}`] ?? null, change: data?.[`${key}_inc`] ?? null, rows: sourceShares(data?.[sources], Infinity) }))
}
/** The change since the previous report: “+12%” or a number. up is null when it is zero or unknown. */
export function changeOf(value) {
  if (value == null || value === '') return { text: '与上一期相比：未知', up: null }
  const number = typeof value === 'number' ? value : Number.parseFloat(String(value))
  return { text: `与上一期相比 ${typeof value === 'number' && value > 0 ? '+' : ''}${value}`, up: !Number.isFinite(number) || number === 0 ? null : number > 0 }
}
const only = (row, keys) => row && typeof row === 'object' && !Array.isArray(row) && Object.keys(row).every(key => keys.includes(key))
/** The categories as table rows, or null when the source used another shape and every field has to be shown as it is. */
export function categoryRows(data) {
  const rows = list(data?.item_list)
  return rows.length && rows.every(row => only(row, ['type', 'num', 'detail']) && (row.detail == null || list(row.detail).every(item => only(item, ['type', 'num'])))) ? rows : null
}
