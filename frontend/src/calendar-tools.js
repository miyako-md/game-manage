import { parseBeijingTime, eventGeometry, DAY_MS, formatBeijingDateTime } from './calendar.js'

export const calendarStorageKey = scope => 'gm-calendar:v1:' + (scope ? 'cloud:' + scope : 'local')

// A row's in-snapshot id includes the source and array index, both can change during a backfill.
export function calendarEventKey(event) {
  const { gameId, name, start_at, start_date, end_at, end_date } = event
  return JSON.stringify([gameId, name, event.category || '其他活动', start_at || start_date || '', end_at || end_date || '',
    start_at || start_date || end_at || end_date ? '' : event.version || event.source_post_id || ''])
}

const categories = [
  ['网页活动', /网页|H5/i],
  ['商城活动', /时装|折扣|商城|礼包|特惠/],
  ['武器卡池', /武器|弧盘|申领|研募/],
  ['角色卡池', /角色|卡池|寻访|棋盘|唤取|调频|招募/],
  ['签到福利', /签到|赠礼|登录福利|报到/],
  ['资源双倍', /双倍|加倍|翻倍/],
  ['版本更新', /维护|前瞻|预下载|版本更新/],
]
export const categoryOptions = [{value:'',label:'全部类型'}, ...[...categories.map(([id]) => id), '限时活动'].map(value => ({value,label:value}))]
export function categoryOf(event) {
  const category = event.category || ''
  return (categories.find(([,pattern]) => pattern.test(category))
    || categories.find(([,pattern]) => pattern.test(event.name)))?.[0] || '限时活动'
}

function precise(event, side) {
  const value = event[side + '_at']
  return event[side + '_precision'] === 'day' || !/[T ]\d{2}:\d{2}/.test(value) ? null : parseBeijingTime(value)
}
export function alarmTime(event, hours) {
  const end = precise(event, 'end')
  return end !== null && [1,3,24,72].includes(hours) ? end - hours * 3600000 : null
}
export function eventCountdown(event, now) {
  const start = precise(event,'start'), end = precise(event,'end')
  if (event.stale || event.geometry?.kind === 'invalid') return ''
  const target = start > now ? start : end
  if (target == null || target <= now) return ''
  const minutes = Math.ceil((target-now)/60000)
  return [start > now ? '距开始' : '距截止', minutes >= 1440 && Math.floor(minutes/1440)+' 天',
    minutes%1440 >= 60 && Math.floor(minutes%1440/60)+' 小时', minutes%60 && minutes%60+' 分钟'].filter(Boolean).join(' ')
}

function escapeText(value) {
  return String(value).replace(/([\\,;])/g,'\\$1').replace(/\r\n?|\n/g,'\\n').replace(/[\x00-\x1f\x7f]/g,'')
}
const stamp = ms => new Date(ms).toISOString().replace(/[-:]/g,'').replace(/\.\d{3}/,'')
const day = ms => formatBeijingDateTime(ms).slice(0,10).replaceAll('-','')
function fold(line) {
  let bytes = 0, output = ''
  for (const char of line) {
    const width = encoder.encode(char).length
    if (bytes + width > 75) { output += '\r\n '; bytes = 1 }
    output += char
    bytes += width
  }
  return output
}
const encoder = new TextEncoder()
export function exportCalendar(events, prefs, now = Date.now()) {
  const lines = ['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Game Manage//Calendar//ZH','CALSCALE:GREGORIAN']
  let count = 0
  for (const event of events) {
    const geometry = eventGeometry(event,{start:now,end:now+DAY_MS})
    if (['invalid','undated'].includes(geometry.kind)) continue
    const start = precise(event,'start'), end = precise(event,'end')
    const id = calendarEventKey(event)
    const marker = geometry.start == null && geometry.end != null
    const title = escapeText([event.gameName,event.name,marker ? '截止' : ''].filter(Boolean).join(' · '))
    lines.push('BEGIN:VEVENT','UID:'+escapeText(id)+'@game-manage','DTSTAMP:'+stamp(now),'SUMMARY:'+title,'TRANSP:TRANSPARENT')
    if (start != null && (end != null || geometry.end == null)) {
      lines.push('DTSTART:'+stamp(start))
      if (end > start) lines.push('DTEND:'+stamp(end))
    } else if (marker && end != null) {
      lines.push('DTSTART:'+stamp(end))
    } else {
      // Mixed precision: keep the entire Beijing-day span with exact times in the notes.
      const first = geometry.start ?? geometry.end - DAY_MS
      lines.push('DTSTART;VALUE=DATE:'+day(first))
      if (geometry.end > first) lines.push('DTEND;VALUE=DATE:'+day(geometry.end + (end == null ? 0 : DAY_MS)))
      if (end != null) lines.push('DESCRIPTION:截止 '+formatBeijingDateTime(end)+' 北京时间')
      if (start != null) lines.push('DESCRIPTION:开始 '+formatBeijingDateTime(start)+' 北京时间')
    }
    const alarm = alarmTime(event,prefs[id]?.hours)
    if (alarm > now && !event.stale && !prefs[id]?.done) lines.push('BEGIN:VALARM','ACTION:DISPLAY',
      'TRIGGER;VALUE=DATE-TIME:'+stamp(alarm),'DESCRIPTION:'+title,'END:VALARM')
    lines.push('END:VEVENT')
    count++
  }
  return {count,text:[...lines,'END:VCALENDAR',''].map(fold).join('\r\n')}
}
