import { browserTimeZone } from '../../calendar.js'
// Plans are written in the reader's own time zone; the saved value is an instant.
const name = browserTimeZone()
export const zone = name === 'Asia/Shanghai' ? '北京时间' : `${name} 时间`
export const copy = value => JSON.parse(JSON.stringify(value))
/** For <input type="datetime-local">; empty while unknown. */
export function localInput(time) {
  if (!time) return ''
  const date = new Date(time)
  return new Date(time - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}
export function parseLocal(value) {
  const time = Date.parse(value)
  return Number.isFinite(time) && localInput(time) === value ? time : null
}
export const localText = time => localInput(time).replace('T', ' ')
