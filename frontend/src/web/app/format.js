import { DAY_MS, parseBeijingTime } from '../../calendar.js'

// Everything here is Beijing time, the clock the three games reset by.
const formatter = options => new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', hourCycle: 'h23', ...options })
const clockFormat = formatter({ hour: '2-digit', minute: '2-digit' }), dateFormat = formatter({ month: 'numeric', day: 'numeric' })
const weekFormat = formatter({ weekday: 'short' }), longFormat = formatter({ month: 'long', day: 'numeric', weekday: 'long' })
const HOUR = 3600000

export const clock = time => clockFormat.format(time)
export const date = time => dateFormat.format(time)
export const week = time => weekFormat.format(time)
export const longDate = time => longFormat.format(time)
export const beijingDay = time => Math.floor((time + 8 * HOUR) / DAY_MS)
export const startOfDay = day => day * DAY_MS - 8 * HOUR

/** 今天, 明天, 后天, 昨天, otherwise the date. */
export function dayName(time, now) {
  return ({ '-1': '昨天', 0: '今天', 1: '明天', 2: '后天' })[beijingDay(time) - beijingDay(now)] || date(time)
}
/** How far a time is from now: 5 分钟后, 3 小时 20 分后, 4 天前. */
export function until(time, now) {
  const minutes = Math.round(Math.abs(time - now) / 60000), hours = Math.floor(minutes / 60)
  const text = minutes < 60 ? `${minutes} 分钟` : hours < 48 ? `${hours} 小时${hours < 10 && minutes % 60 ? ` ${minutes % 60} 分` : ''}` : `${Math.floor(hours / 24)} 天`
  return minutes === 0 ? '刚刚' : text + (time < now ? '前' : '后')
}
/** A source timestamp as 今天 08:15; 时间未提供 when the source gave none. */
export function readAt(value, now) {
  const time = parseBeijingTime(value)
  return time == null ? '时间未提供' : `${dayName(time, now)} ${clock(time)}`
}
/** The next daily 04:00, when the games start a new day. */
export function nextReset(now, daily = true) {
  let time = startOfDay(beijingDay(now)) + 4 * HOUR
  if (time <= now) time += DAY_MS
  while (!daily && new Date(time + 8 * HOUR).getUTCDay() !== 1) time += DAY_MS
  return time
}
/** A time for <input type="datetime-local">, in Beijing time; empty when unknown. */
export const beijingInput = time => time == null ? '' : new Date(time + 8 * HOUR).toISOString().slice(0, 16)
