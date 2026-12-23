import { DAY_MS, eventGeometry, eventStatus, isEstimatedEnd, parseBeijingTime } from '../../../calendar.js'
import { clock, date, dayName } from '../../app/format.js'

const known = value => typeof value === 'number' && Number.isFinite(value)

/**
 * One card of 日常和周常. `period` is 今天 or 本周; without one it is a longer count that is only listed.
 * `current`: the reading speaks about the cycle that runs now. Only then may it say 做完了.
 */
export function cycleCard({ key, name, period = '', note = '', value, total, remain, current = true, over = false }) {
  const counted = known(value) && known(total) && total > 0, before = current ? '' : '上次读取时'
  const done = current && !over && (known(remain) ? remain === 0 : counted && value >= total)
  const status = over ? '已可重置，等待同步' : known(remain) ? (remain ? `${before}还剩 ${remain} 次` : current ? '用完了' : '上次读取时已用完')
    : !counted ? '' : value >= total ? (current ? '做完了' : '上次读取时已完成') : `${before}还差 ${(total - value).toLocaleString('zh-CN')}`
  return { key, name, period, note, value: known(value) ? value : null, total: known(total) && total > 0 ? total : null, remain: known(remain) ? remain : null, done, old: !current || over, status }
}
/** The day and the week first, then the longer counts, then the names of what the source left out. */
export function sortCards(cards) {
  const given = card => card.remain != null || card.value != null, order = card => ['今天', '本周'].indexOf(card.period), first = card => given(card) && card.period && (card.remain != null || card.total != null)
  return { main: cards.filter(first).sort((a, b) => order(a) - order(b)), rest: cards.filter(card => given(card) && !first(card)), missing: cards.filter(card => !given(card)) }
}

/** The events of one game that run now and are not ticked off: what ends first in front, no known end last. */
export function runningEvents(events, game, marks, now) {
  return events.filter(event => event.gameId === game && !marks.markOf(event).done).flatMap(event => {
    const { kind, start, end, permanent } = eventGeometry(event, { start: now, end: now + DAY_MS }), status = eventStatus(event, now)
    if (kind === 'invalid' || kind === 'undated' || status === '未开始' || (end != null && end <= now)) return []
    // A date without a clock belongs to that whole day; only the day is named.
    const day = !event.end_at || event.end_precision === 'day' ? parseBeijingTime(event.end_at || event.end_date) : null
    return [{ event, start, end, permanent: !!permanent, when: end == null ? '' : `${isEstimatedEnd(event) ? '预计 ' : ''}${day == null ? `${dayName(end, now)} ${clock(end)} ` : `${date(day)} 当日`}截止` }]
  }).sort((a, b) => a.permanent - b.permanent || (a.end ?? Infinity) - (b.end ?? Infinity) || 0)
}
