import { DAY_MS, addBrowserDays, browserCalendarDaysRange, browserCalendarRange, browserDayStart, browserEventGeometry, browserEventStatus, browserTimeZone, browserVersionCalendarRange, collectVersionCalendars, deadlineLabel, isEstimatedEnd } from '../../calendar.js'
import { calendarEventKey, categoryOf, exportCalendar } from '../../calendar-tools.js'
import { calendarCategory } from '../../calendar-presentation.js'
import { collectionState, hasFreshPublicFallback } from '../../snapshot-state.js'
import { until } from '../app/format.js'

// The calendar speaks the reader's own time zone, like the calendar it is imported into (calendar.js, browser*).
const local = options => new Intl.DateTimeFormat('zh-CN', { hourCycle: 'h23', ...options })
const dayFormat = local({ month: 'numeric', day: 'numeric' }), clockFormat = local({ hour: '2-digit', minute: '2-digit' }), headingFormat = local({ month: 'long', day: 'numeric', weekday: 'long' }), weekFormat = local({ weekday: 'long' })
export const zoneName = () => { const zone = browserTimeZone(); return zone === 'Asia/Shanghai' ? '北京时间' : `${zone} 时间` }
export const localDay = time => dayFormat.format(time)
export const localClock = time => clockFormat.format(time)
export const MODES = [['version', '当前版本'], ['rolling', '近 30 天'], ['month', '整月'], ['fortnight', '14 天']]
const PAST = 45, AHEAD = 120

/** Banners by the source's own category; a word in an event's name proves nothing. */
export const isBanner = event => ['characters', 'equipment'].includes(calendarCategory(event).key)

const dateOnlyEnd = event => !event.end_at || event.end_precision === 'day'
/** The end as short as a bar allows: 1/5, 预计 1/5, 永久开放, 截止未公布. */
export function endLabel(event) {
  const { end, permanent, kind } = event.geometry
  if (kind === 'invalid') return '日期待核对'
  if (permanent) return '永久开放'
  if (end == null) return deadlineLabel(event) || '截止未公布'
  return (isEstimatedEnd(event) ? '预计 ' : '') + localDay(end - (dateOnlyEnd(event) ? 1 : 0))
}
/** The end with its clock when the source gave one. */
export const endTime = event => event.geometry.end == null || event.geometry.permanent ? endLabel(event) : dateOnlyEnd(event) ? endLabel(event) + ' 当日' : `${endLabel(event)} ${localClock(event.geometry.end)}`
export const endWords = event => event.geometry.end == null || event.geometry.permanent ? endLabel(event) : `${endTime(event)}${dateOnlyEnd(event) ? '' : ' '}截止`

/** A category is a short label, but a notice about several banners leaves half its heading there. */
export function kindOf({ category }) {
  const label = typeof category === 'string' ? category.trim() : ''
  return label.length < 13 ? label || '限时活动' : /(?:角色|武器)(?:活动|联动)唤取/.exec(label)?.[0] || '限时活动'
}

/** What stands under an event's name: the time left, or why none can be given. */
export function timeLeft(event, now) {
  const { start, end, kind, permanent } = event.geometry
  if (kind === 'invalid') return '日期待核对'
  if (kind === 'undated') return '起止时间未公布'
  if (start != null && start > now) return `${until(start, now)}开始`
  if (permanent) return '永久开放'
  // “版本更新维护前” says more than that nothing is known.
  if (end == null) return /前$/.test(event.end_text || '') && event.end_text.length < 15 ? `${event.end_text}截止，时间未定` : endLabel(event)
  if (end <= now) return isEstimatedEnd(event) ? '预计已结束' : '已结束'
  // Only the day is known, so hours would be made up.
  const days = Math.round((browserDayStart(end - 1) - browserDayStart(now)) / DAY_MS), left = dateOnlyEnd(event) ? days ? `剩 ${days} 天` : '今天截止' : `剩 ${end - now < 60000 ? '不到 1 分钟' : until(end, now).replace(/后$/, '')}`
  return (isEstimatedEnd(event) ? '预计' : '') + left + (start == null ? '，开始时间未公布' : '')
}

export function calendarRange(mode, anchor, events, now) {
  if (mode !== 'version') return browserCalendarRange(anchor, mode)
  const range = browserVersionCalendarRange(events.filter(event => !event.permanent), now)
  if (!range) return browserCalendarRange(now, 'rolling')
  // Permanent events run through any range. One old or far event must not squeeze the days that matter; its bar is cut at the edge instead.
  const today = browserDayStart(now)
  return browserCalendarDaysRange(Math.max(range.start, addBrowserDays(today, -PAST)), Math.max(addBrowserDays(today, 7), Math.min(range.end, addBrowserDays(today, AHEAD))))
}
/** The events of a view: those of the current versions, or everything the range shows. */
export function calendarEvents({ mode, games, snapshots, all, game, now }) {
  const rows = mode === 'version' ? collectVersionCalendars(games, snapshots, game, now).flatMap(calendar => calendar.events) : all.filter(event => !game || event.gameId === game)
  return rows.map(event => ({ ...event, key: calendarEventKey(event), type: categoryOf(event), estimated: isEstimatedEnd(event) }))
}
export const withGeometry = (event, range, now) => ({ ...event, geometry: browserEventGeometry(event, range), status: browserEventStatus(event, now) })

/** Running, ending within three days for certain, by estimate, and not yet started. */
export function countEvents(events, now) {
  const running = events.filter(event => event.status === '进行中'), soon = running.filter(event => event.geometry.end != null && event.geometry.end - now <= 3 * DAY_MS)
  return { running: running.length, soon: soon.filter(event => !event.estimated).length, maybe: soon.filter(event => event.estimated).length, upcoming: events.filter(event => event.status === '未开始').length }
}

/** Days with what starts or ends then, then what has no day, then what is over. */
export function dayGroups(events, now) {
  const groups = new Map(), today = browserDayStart(now)
  for (const event of events) {
    const { start, end, kind, permanent } = event.geometry, starts = start != null && start > now
    const time = starts ? start : end == null ? null : end - (dateOnlyEnd(event) ? 1 : 0)
    const day = kind === 'invalid' || permanent || time == null || (end != null && end <= now) ? null : browserDayStart(time)
    const [key, title] = kind === 'invalid' ? ['x3', '日期待核对'] : permanent ? ['x2', '永久开放'] : end != null && end <= now ? ['x4', '已结束'] : day == null ? ['x1', '截止未公布'] : [String(day), headingFormat.format(day)]
    if (!groups.has(key)) groups.set(key, { key, title, date: day == null ? '' : localDay(day), week: day == null ? '' : weekFormat.format(day), note: day === today ? '今天' : day === addBrowserDays(today, 1) ? '明天' : '', soon: day != null && day - today < 3 * DAY_MS, day, rows: [] })
    groups.get(key).rows.push({ event, starts, time })
  }
  return [...groups.values()].sort((a, b) => (a.day ?? Infinity) - (b.day ?? Infinity) || (a.key < b.key ? -1 : 1))
    // Red is for what ends, not for what begins.
    .map(group => ({ ...group, soon: group.soon && group.rows.some(row => !row.starts), rows: group.rows.sort((a, b) => group.key === 'x4' ? b.time - a.time : (a.time ?? 0) - (b.time ?? 0)) }))
}

/**
 * What can be said about each game's events: ok, partial (one source failed, the rest is fresh), stale,
 * failed (kept or no data), never collected, unread. `read` marks a failed request rather than a failed source.
 */
export function feedStates(games, snapshots, errors) {
  return games.map(({ game_id, display_name }) => {
    const snapshot = snapshots[game_id]?.events, kept = Array.isArray(snapshot?.payload), collected = collectionState(snapshot), error = errors[`${game_id}:events`]
    const state = error ? 'read' : hasFreshPublicFallback(snapshot) ? 'partial' : collected === 'failed' ? 'failed' : collected === 'never' ? 'never' : !kept ? 'unread' : snapshot.stale ? 'stale' : 'ok'
    return { game_id, name: display_name, state, kept, error, fetchedAt: snapshot?.fetched_at }
  })
}
export function emptyReason({ filtered, states }) {
  const has = state => states.some(row => row.state === state)
  if (filtered) return ['没有符合筛选的活动', '当前筛选把活动都排除了。']
  if (has('read')) return ['活动读取失败', '没有可以显示的旧数据，稍后会自动重试。']
  if (has('failed')) return ['活动来源暂时不可用', '没有可以显示的旧数据，稍后会自动重试。']
  if (has('never')) return ['还没有采集过活动', '首次采集完成后会显示在这里。']
  if (has('unread')) return ['活动还没有读取', '点“更新显示”再试一次。']
  return ['目前没有活动', '来源读取成功，但没有列出活动。']
}

/** Saves the events as a calendar file. Returns how many had a usable date. */
export function downloadCalendar(events, marks) {
  const { count, text } = exportCalendar(events, marks)
  if (!count) return 0
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([text], { type: 'text/calendar;charset=utf-8' })); link.download = '游戏管家.ics'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  return count
}
