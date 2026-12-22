import { attendanceCount, attendanceEnvelope, attendanceRows } from '../../../endfield-attendance.js'

const NOW = { signed: '今天已签到', unsigned: '今天还没签到', unknown: '签到状态未知' }
const BEFORE = { signed: '上次读取时已签到', unsigned: '上次读取时未签到', unknown: '签到状态未知' }
const known = status => ['signed', 'unsigned'].includes(status)
export const dayText = done => done === true ? '已签到' : done === false ? '未签到' : '状态未知'
export const dayName = value => Number.isInteger(value) && value > 0 ? `第 ${value} 日` : '签到日序未知'
export const awardText = award => `${typeof award === 'string' ? award : award?.name || '名称未提供'}${award?.count != null ? ` × ${award.count}` : ''}`

/**
 * What one attendance answer proves. `error` is the failure of the latest read: the older answer stays,
 * but it no longer speaks about today.
 */
export function attendanceView(value, error = '') {
  const data = attendanceEnvelope(value), calendar = attendanceRows(data?.calendar), status = known(data?.status) ? data.status : 'unknown'
  const problem = error || (typeof data?.error === 'string' ? data.error : ''), stale = !!data && !!(data.stale || problem)
  const observed = !!(data?.updated_at || data?.signed_at || calendar.length || attendanceRows(data?.awards).length || attendanceRows(data?.records).length || known(data?.status))
  // Today is the last signed day once signed, and the first open day before that.
  const today = stale ? -1 : status === 'signed' ? calendar.findLastIndex(row => row.done === true) : status === 'unsigned' ? calendar.findIndex(row => row.done === false) : -1
  return { data, calendar, problem, stale, observed, today, count: attendanceCount(calendar), supported: data?.supported !== false,
    awards: attendanceRows(data?.awards), records: attendanceRows(data?.records), title: !observed ? '还没有签到记录' : (stale ? BEFORE : NOW)[status] }
}
