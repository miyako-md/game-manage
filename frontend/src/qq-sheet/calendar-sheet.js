import { DAY_MS, beijingDayStart, collectCalendarEvents, isEstimatedEnd, parseBeijingTime } from '../calendar.js'
import { beijingDay } from '../web/app/format.js'

/** The calendar of all games leaves out what is further away than this, counted in Beijing dates. */
export const LIMIT_DAYS = 21
/** Dates on the line at the top, 今天 included. More would run into each other. */
export const AXIS_POINTS = 7
// The board of 异环 is always announced as 限定棋盘. 终末地's 角色寻访 covers several kinds, so it keeps its name.
const CATEGORY_NAMES = { nte: { 角色卡池: '限定角色棋盘' } }

const shifted = time => new Date(time + 8 * 3600000)
export const monthDay = time => { const date = shifted(time); return { month: date.getUTCMonth() + 1, day: date.getUTCDate() } }
export const slashDate = time => { const { month, day } = monthDay(time); return `${month}/${day}` }
export const longDate = time => { const { month, day } = monthDay(time); return `${month}月${day}日` }
const clock = time => shifted(time).toISOString().slice(11, 16)

/** {time, exact}: exact is false when the source only gave the date. The end of a date is its last moment. */
function boundary(event, side) {
  const at = event[`${side}_at`], onlyDay = event[`${side}_precision`] === 'day' || /^\d{4}-\d{2}-\d{2}$/.test(at || '')
  const exact = onlyDay ? null : parseBeijingTime(at)
  if (exact != null) return { time: exact, exact: true }
  const day = beijingDayStart(event[`${side}_date`] || (onlyDay ? at : null) || '')
  return { time: day == null ? null : side === 'end' ? day + DAY_MS - 1 : day, exact: false }
}

// A notice about several pools once left its whole sentence here, starting with a mark.
const isCategory = text => typeof text === 'string' && text.length <= 16 && /^[\p{L}\p{N}]/u.test(text)
const isPool = event => /卡池|唤取|寻访$/.test(event.sourceCategory) && !/武器/.test(event.sourceCategory)

/** Every event once, with its times read. */
export function readEvents(games, snapshots) {
  const kept = new Map()
  for (const event of collectCalendarEvents(games, snapshots)) {
    if (!event.name) continue
    const start = boundary(event, 'start'), end = boundary(event, 'end')
    if (start.time != null && end.time != null && end.time <= start.time) end.time = null
    const good = isCategory(event.category), sourceCategory = good ? event.category : '活动'
    const row = {
      ...event, name: event.name.replace(/ · (阶段 \d+)$/, ' $1'), good, sourceCategory,
      category: CATEGORY_NAMES[event.gameId]?.[sourceCategory] || sourceCategory,
      start: start.time, startExact: start.exact, end: end.time, endExact: end.exact,
      estimatedStart: !!event.start_estimated, estimatedEnd: isEstimatedEnd(event),
    }
    const key = JSON.stringify([row.gameId, row.name, row.start, row.end]), found = kept.get(key)
    // The same event read twice: keep the one whose category is a category.
    if (!found || !found.good && good) kept.set(key, row)
  }
  return [...kept.values()]
}

/** What the picture lists. `all` is the calendar of one game, which leaves nothing out. */
export function calendarContent(events, now, all) {
  const days = time => beijingDay(time) - beijingDay(now), near = time => all || days(time) <= LIMIT_DAYS
  const waiting = event => event.start != null && event.start > now
  const running = events.filter(event => !waiting(event) && event.end != null && event.end > now).sort((a, b) => a.end - b.end)
  const coming = events.filter(waiting).sort((a, b) => a.start - b.start)
  const permanent = events.filter(event => !waiting(event) && event.end == null && event.permanent)
  const unknown = events.filter(event => !waiting(event) && event.end == null && !event.permanent)
  const live = running.filter(event => near(event.end)), soon = coming.filter(event => near(event.start)), byDay = new Map()
  for (const event of live) {
    const day = beijingDay(event.end)
    if (!byDay.has(day)) byDay.set(day, [])
    byDay.get(day).push(event)
  }
  return {
    live, soon, permanent, unknown, later: running.length - live.length, far: coming.length - soon.length,
    groups: [...byDay].map(([day, list]) => ({ day, date: slashDate(list[0].end), left: days(list[0].end), count: list.length, ...arrange(list) })),
  }
}

/** Pools are shown large, unless there is only one; two events of a day are both large. */
function arrange(list) {
  const pools = list.filter(isPool)
  if (list.length === 2) return { large: list, small: [] }
  return pools.length === 1 ? { large: [], small: list } : { large: pools, small: list.filter(event => !isPool(event)) }
}

export const endText = event => event.endExact ? `${event.estimatedEnd ? '约 ' : ''}${clock(event.end)}` : event.estimatedEnd ? `约 ${longDate(event.end)}` : ''
export function startText(event, now) {
  const left = beijingDay(event.start) - beijingDay(now), day = left === 0 ? '今天' : left === 1 ? '明天' : longDate(event.start)
  return `${event.estimatedStart ? '约 ' : ''}${day}${event.startExact ? ` ${clock(event.start)}` : ''}`
}
export const leftText = days => days === 0 ? '今天' : days === 1 ? '明天' : `还有 ${days} 天`

/** One line for every game whose events are old, unread or missing. */
export function sourceNotes(games, snapshots, now) {
  return games.flatMap(({ game_id: gameId }) => {
    const read = snapshots[gameId]?.events || {}, time = parseBeijingTime(read.fetched_at), rows = read.payload
    const of = time => time == null ? '更新时间未知' : `更新于 ${longDate(time)}`
    if (!Array.isArray(rows)) return [{ gameId, text: read.state === 'never' ? '还没有活动数据' : '活动数据读取失败' }]
    if (read.stale) return [{ gameId, text: `活动数据已过期，${of(time)}` }]
    if (!rows.length) return [{ gameId, text: '没有公布的活动' }]
    const old = readEvents([{ game_id: gameId }], snapshots).filter(event => event.source_stale && !(event.end != null && event.end <= now))
    const times = old.map(event => parseBeijingTime(event.fetched_at)).filter(value => value != null)
    return old.length ? [{ gameId, text: `${old.length} 个活动的数据已过期，${of(times.length ? Math.min(...times) : null)}` }] : []
  })
}

/** 12月23日, or one date per game when they differ. '' when no game was read. */
export function updatedText(games, snapshots, name) {
  const dates = games.flatMap(({ game_id: gameId }) => {
    const read = snapshots[gameId]?.events, time = Array.isArray(read?.payload) ? parseBeijingTime(read.fetched_at) : null
    return time == null ? [] : [[gameId, longDate(time)]]
  })
  if (new Set(dates.map(([, date]) => date)).size < 2) return dates[0]?.[1] || ''
  return dates.map(([gameId, date]) => `${name(gameId)} ${date}`).join('、')
}
