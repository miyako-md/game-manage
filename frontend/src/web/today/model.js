import { DAY_MS, isEstimatedEnd, parseBeijingTime } from '../../calendar.js'
import { calendarEventKey } from '../../calendar-tools.js'
import { dailyTasks } from '../../overview-data.js'
import { customTasks } from '../../overview-planner.js'
import { upcomingEvents } from '../../dashboard.js'
import { beijingDay, clock, date, dayName, nextReset, until, week } from '../app/format.js'
import { gameOf } from '../app/games.js'
import { isBanner } from '../calendar/model.js'

export const GROUPS = [['now', '现在'], ['day', '24 小时内'], ['week', '7 天内'], ['later', '之后'], ['undated', '时间未公布'], ['pending', '待更新']]
export const KINDS = ['体力', '日常', '活动', '卡池']
const isDay = (event, side) => !event[side + '_at'] || event[side + '_precision'] === 'day'

const groupAt = (at, now) => at == null ? 'undated' : at <= now ? 'now' : at - now < DAY_MS ? 'day' : at - now < 7 * DAY_MS ? 'week' : 'later'
export const deadlineOf = event => ({
  at: event.endBoundary, day: event.endTime, dayOnly: isDay(event, 'end'), estimated: isEstimatedEnd(event), manual: event.end_precision === 'manual',
})

/** Events that have not ended, soonest deadline first, each with its mark. */
export function openEvents(games, snapshots, marks, now) {
  return upcomingEvents(games, snapshots, now).map(event => ({ ...event, ...deadlineOf(event), key: calendarEventKey(event), done: !!marks.markOf(event).done }))
    .sort((a, b) => a.endBoundary - b.endBoundary)
}
/** Certain deadlines within three days of events that are running. Estimates are counted apart. */
export const endingSoon = (events, now, estimated = false) => events.filter(event => !event.done && !event.upcoming && !event.stale && event.estimated === estimated && event.endBoundary - now < 3 * DAY_MS)

/**
 * One row for everything with a time: stamina, daily and weekly progress, the reader's own tasks,
 * events that end and events that start. A row that depends on data known to be old is 待更新 and
 * makes no claim about now.
 */
export function timetable({ cards, events, tasks, now, shows = () => true }) {
  const rows = []
  if (shows('games')) for (const card of cards) {
    const { stamina, game_id: game } = card, name = gameOf(game).resource, amount = `${stamina.value ?? '—'} / ${stamina.maximum ?? '—'}`
    if (['none', 'unknown'].includes(stamina.state)) continue
    const row = { id: 'stamina:' + game, game, kind: '体力', at: stamina.at, done: false }
    if (stamina.state === 'old') rows.push({ ...row, group: 'pending', title: name, detail: `上次读取 ${amount}` })
    else if (stamina.state === 'full') rows.push({ ...row, group: 'now', title: name + '已满', detail: '', current: stamina.value, total: stamina.maximum })
    else rows.push({ ...row, group: groupAt(stamina.at, now), title: name + '回满', detail: '', current: stamina.value, total: stamina.maximum })
  }
  if (shows('tasks')) {
    const expired = new Set(cards.filter(card => card.expired).map(card => card.game_id))
    for (const task of dailyTasks(cards, Object.fromEntries(cards.map(card => [card.game_id, card.snapshots])), now)) {
      const pending = task.pending || expired.has(task.gameId), amount = task.total == null ? `${task.current} ${task.unit}` : `${task.current} / ${task.total}`
      rows.push({ id: task.key, game: task.gameId, kind: '日常', title: task.name, at: pending ? null : task.resetAt, done: !pending && task.done, group: pending ? 'pending' : groupAt(task.resetAt, now),
        detail: pending ? `上次读取 ${amount}` : [task.daily ? '每日' : '每周', task.total == null && `剩 ${amount}`, task.retained && '来源待更新'].filter(Boolean).join('，'),
        ...(!pending && task.total != null && { current: task.current, total: task.total }) })
    }
    for (const task of customTasks(tasks, now)) {
      const at = nextReset(now, task.daily)
      rows.push({ id: task.key, kind: '日常', title: task.name, detail: `${task.priority ? '优先，' : ''}${task.daily ? '每日' : '每周一'} 04:00 重置`, at, done: task.done, priority: !!task.priority, group: groupAt(at, now), task })
    }
  }
  if (shows('events')) for (const event of events) {
    const start = parseBeijingTime(event.start_at || event.start_date), starts = event.upcoming && start != null
    const at = starts ? start : event.endBoundary
    rows.push({ id: 'event:' + event.key, game: event.gameId, kind: isBanner(event) ? '卡池' : '活动', title: event.name || '未命名活动', at, day: starts ? start : event.endTime, done: event.done,
      dayOnly: starts ? isDay(event, 'start') : event.dayOnly, estimated: starts ? !!event.start_estimated : event.estimated, starts, ends: !starts, event, group: groupAt(at, now),
      detail: [event.category || '限时活动', starts ? '开始' : event.manual ? '管理员修正的截止时间' : '', event.stale && '来源待更新'].filter(Boolean).join('，') })
  }
  return rows
}

/** Rows by group in reading order: open before done, the reader's priority first, then by time. */
export function grouped(rows) {
  return GROUPS.map(([group, label]) => ({ group, label, rows: rows.filter(row => row.group === group)
    .sort((a, b) => a.done - b.done || !!b.priority - !!a.priority || (a.at ?? 0) - (b.at ?? 0)) })).filter(entry => entry.rows.length)
}

/** The large and the small text of a row's time. */
export function timeOf(row, now) {
  if (row.group === 'pending') return ['待更新', '']
  if (row.group === 'now') return ['现在', '']
  if (row.at == null) return ['—', '']
  const soon = row.at - now < DAY_MS
  if (row.dayOnly) return [date(row.day), `${dayName(row.day, now)}，时刻未公布`]
  return soon ? [clock(row.at), until(row.at, now)] : [date(row.at), `${week(row.at)} ${clock(row.at)}`]
}
/** A whole sentence for one stop on the map. */
export function stopText(row, now) {
  const what = `${row.title}${row.ends ? '结束' : row.starts ? '开始' : row.kind === '体力' ? '' : '重置'}`
  return `${what}，${row.estimated ? '预计 ' : ''}${row.group === 'now' ? '现在' : row.dayOnly ? `${dayName(row.day, now)}，时刻未公布` : `${dayName(row.at, now)} ${clock(row.at)}`}`
}

/** Deadlines per day for the next days, today first; `soft` counts the estimated ones. */
export function deadlineDays(events, now, count) {
  const today = beijingDay(now)
  return Array.from({ length: count }, (_, index) => {
    const time = now + index * DAY_MS, rows = events.filter(event => !event.done && beijingDay(event.endTime) === today + index), soft = rows.filter(event => event.estimated).length
    const label = index === 0 ? '今天' : count === 7 ? week(time) : date(time)
    return { time, rows, soft, firm: rows.length - soft, label: count === 7 || index % 5 === 0 ? label : '',
      text: `${date(time)}，${[rows.length - soft && `${rows.length - soft} 项结束`, soft && `${soft} 项预计结束`].filter(Boolean).join('，') || '没有活动结束'}` }
  })
}
