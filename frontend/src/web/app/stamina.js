import { parseBeijingTime } from '../../calendar.js'
import { clock, dayName } from './format.js'

/**
 * The one place that judges stamina: is the reading current and complete, and only then is it full?
 * state: none (this authorization has no stamina), unknown, old (kept from an earlier reading), full, filling.
 */
export function staminaOf(summary, { outdated, now }) {
  const { value, maximum, percent, hasStamina } = summary, known = value != null && maximum != null
  const result = (state, text, at = null) => ({ state, text, at, value, maximum, percent })
  // Without stamina the summary counts pulls instead, which must never be read as stamina.
  if (!hasStamina) return { state: 'none', text: '此授权不提供体力', at: null, value: null, maximum: null, percent: null }
  if (!known) return result('unknown', summary.fetchedAt ? '来源未提供' : '尚未同步')
  if (outdated || summary.stale) return result('old', '上次读取的数据，待更新')
  if (value >= maximum) return result('full', '已满')
  const at = parseBeijingTime(summary.expectedFullAt)
  if (at == null) return result('filling', '回满时间未提供')
  // The expected time has passed since the last reading: it should be full, which only a new reading confirms.
  if (at <= now) return result('filling', `预计 ${dayName(at, now)} ${clock(at)} 已满，待确认`)
  return result('filling', `${dayName(at, now)} ${clock(at)} 回满`, at)
}
