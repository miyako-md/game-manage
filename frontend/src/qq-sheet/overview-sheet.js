import { DAY_MS, parseBeijingTime } from '../calendar.js'
import { summaryFor } from '../dashboard.js'
import { dailyTasks } from '../overview-data.js'
import { expiredAccess } from '../overview-planner.js'
import { collectionState } from '../snapshot-state.js'
import { beijingDay, clock } from '../web/app/format.js'
import { staminaOf } from '../web/app/stamina.js'
import { mostUrgent } from '../web/today/advice.js'
import { calendarContent, longDate, readEvents, sourceNotes } from './calendar-sheet.js'

const HOUR = 3600000
const number = value => typeof value === 'number' && Number.isFinite(value) ? value : null
const dayGap = (time, now) => beijingDay(time) - beijingDay(now)
/** 今天, 明天, otherwise 12月25日. */
export const dayText = (time, now) => ({ '-1': '昨天', 0: '今天', 1: '明天' })[dayGap(time, now)] || longDate(time)
const readText = (envelope, now) => { const time = parseBeijingTime(envelope?.fetched_at); return time == null ? '上次' : `${dayText(time, now)} ${clock(time)}` }
/** 12月24日 星期四 20:30 */
export const dateLine = now => `${longDate(now)} 星期${'日一二三四五六'[new Date(now + 8 * HOUR).getUTCDay()]} ${clock(now)}`

/** The Monday 04:00 that began the week of this moment. */
const WEEK = 7 * DAY_MS, MONDAY = Date.UTC(2024, 0, 1) - 4 * HOUR
const weekStart = time => time - ((time - MONDAY) % WEEK + WEEK) % WEEK
/** A weekly count read before the last Monday 04:00 belongs to a week that is over. */
const weekOver = (envelope, now) => { const time = parseBeijingTime(envelope?.fetched_at); return time == null || weekStart(time) < weekStart(now) }

/** What a game's card says, judged by the website's own rules. `full` is for the picture of one game, which has room for more. */
export function readCard(card, now, full = false) {
  const { game_id, account, stamina, progress, challenge } = card
  const snapshots = Object.fromEntries(Object.entries({ account, stamina, progress }).filter(([, part]) => part))
  const summary = summaryFor({ game_id, capabilities: stamina ? ['stamina'] : [] }, snapshots), expired = expiredAccess(null, { ...snapshots, challenge })
  const read = { ...card, snapshots, summary, expired, stamina: staminaOf(summary, { outdated: expired || collectionState(stamina) === 'failed', now }), envelope: stamina }
  // The site only reads a nickname and level from a payload it knows; a name says nothing about freshness.
  const { nickname, level } = account?.payload || {}
  read.who = [nickname, level == null ? '' : `${level} 级`].filter(Boolean).join(' ')
  read.todos = todosOf(read, now, full)
  read.line = lineOf(read, now)
  return read
}

/** The words beside the number, and whether they ask for something. */
function lineOf({ stamina, expired, envelope }, now) {
  if (expired) return { text: '授权已过期，需要重新授权', warn: true }
  if (stamina.state === 'none') return { text: '没有接入森空岛，看不到理智' }
  if (stamina.state === 'unknown') return { text: envelope?.fetched_at ? '来源没有提供' : '还没有读取过' }
  if (stamina.state === 'old') return { text: `${readText(envelope, now)} 的数据，待更新`, warn: true }
  return { text: stamina.text, warn: stamina.state === 'full' }
}

const PERIODIC = /逆境深塔|冥歌海墟|终焉矩阵|电台等级|先约电台/, BOSS = /^战歌重奏/, ROGUE = '千道门扉的异想', STORE = '结晶单质'
/** Daily and weekly progress. `left` is the same for the sentence at the top, '' when nothing is left. */
function todosOf(card, now, full) {
  const { game_id: gameId, snapshots, stamina } = card
  const tasks = dailyTasks([card], { [gameId]: snapshots }, now).filter(task => !PERIODIC.test(task.name) && ![ROGUE, STORE].includes(task.name))
  if (gameId === 'wuthering_waves' && !tasks.some(task => BOSS.test(task.name))) {
    // Its reset time is often missing. It is shown like the weekly count of 异环, which never has one.
    const item = Array.isArray(snapshots.progress?.payload) ? snapshots.progress.payload.find(row => BOSS.test(row.name) && number(row.cur) != null && row.total > 0) : null
    const reset = parseBeijingTime(item?.refresh_at), pending = collectionState(snapshots.progress) === 'failed' || (reset != null ? reset <= now : weekOver(snapshots.progress, now))
    if (item) tasks.push({ name: item.name, current: item.cur, total: item.total, pending, done: !pending && item.cur >= item.total })
  }
  const rows = tasks.map(({ name: title, current, total, daily, ...task }) => {
    const pending = task.pending || card.expired || gameId === 'nte' && !daily && weekOver(snapshots.stamina, now), done = task.done && !pending
    const name = title.replace(/剩余$/, '').replace(/收取次数$/, ''), rest = total == null ? current : total - current
    const times = total == null || BOSS.test(name), text = times ? `还剩 ${rest} 次` : daily ? `${current} / ${total}` : `还差 ${rest} 项`
    return { name, done, pending, value: pending ? '待更新' : done ? '已完成' : text, left: pending || done ? '' : times ? name + text : `${name}还差 ${rest}${daily ? '' : ' 项'}` }
  })
  const { city_current: city, city_maximum: most } = snapshots.stamina?.payload || {}, old = card.expired || stamina.state === 'old'
  if (gameId === 'nte' && number(city) != null) rows.push({ name: '都市活力', done: false, pending: old, value: old ? '待更新' : `${city} / ${number(most) ?? '未知'}`, left: '' })
  const store = full && gameId === 'wuthering_waves' && Array.isArray(snapshots.progress?.payload) && snapshots.progress.payload.find(row => row.name === STORE && number(row.cur) != null)
  if (store) { const pending = card.expired || collectionState(snapshots.progress) === 'failed'; rows.push({ name: STORE, done: false, pending, value: pending ? '待更新' : `${store.cur} / ${number(store.total) ?? '未知'}`, left: '' }) }
  return rows
}

/** The one thing to say first, about the game the site's 今日 page would put first. */
export function headline(cards, full = false) {
  const card = mostUrgent(cards), { stamina, todos, line } = card
  const left = todos.map(todo => todo.left).filter(Boolean).slice(0, 3).join('，'), amount = `${stamina.value} / ${stamina.maximum}`
  const word = full && card.game_id === 'endfield' ? '理智' : '体力', named = text => text.replace('体力', word)
  const say = (title, ...text) => ({ card, title: named(title), text: named(text.filter(Boolean).join('，')) })
  if (stamina.state === 'full') return say('体力已满', left)
  if (stamina.state === 'filling' && stamina.at != null) return say(line.text, full ? '' : `现在 ${amount}`, left)
  if (card.expired) return say('授权已过期', '重新授权后继续更新')
  if (stamina.state === 'filling') return say(`体力 ${amount}`, line.text, left)
  if (stamina.state === 'old') return say('体力待更新', `${line.text.replace('，待更新', '')}是 ${amount}`)
  return say(stamina.state === 'none' ? '看不到理智' : '体力未知', line.text.replace('，看不到理智', ''), left)
}

/** Readings this much older than the newest one say so on their own card; the footer speaks for the others. */
const OLDER = HOUR
export function readings(cards, now) {
  const times = cards.map(card => ({ id: card.game_id, time: ['none', 'unknown'].includes(card.stamina.state) ? null : parseBeijingTime(card.envelope?.fetched_at), said: card.stamina.state === 'old' })).filter(row => row.time != null)
  const newest = Math.max(...times.map(row => row.time)), late = times.filter(row => !row.said && newest - row.time > OLDER)
  const rest = times.filter(row => !row.said && !late.includes(row)).map(row => row.time), text = time => dayGap(time, now) === 0 ? clock(time) : `${longDate(time)} ${clock(time)}`
  return { late: Object.fromEntries(late.map(row => [row.id, `体力更新于 ${text(row.time)}`])), updated: rest.length ? text(Math.min(...rest)) : '' }
}

/** The end of the picture of one game: when its data was read, or since when it stands still. */
export function updatedLine(card, now) {
  const { updated } = readings([card], now), time = parseBeijingTime(card.envelope?.fetched_at)
  return updated ? `数据更新于 ${updated}` : time == null ? '没有可用的更新时间' : `数据停在 ${longDate(time)} ${clock(time)}`
}

const unitOf = (name, total) => /深塔/.test(name) ? '星' : /电台/.test(name) ? '级' : name === ROGUE ? '分' : total >= 1000 ? '分' : ''
/** What runs for weeks, by the date it ends. After that date the old number says nothing about the new cycle. */
export function periods(cards, now, full = false) {
  const tiles = cards.flatMap(card => {
    const { game_id: gameId, snapshots, challenge } = card, rows = []
    const add = (part, name, value, total, unit, end, verb, estimated) => {
      const at = parseBeijingTime(end), over = at != null && at <= now, days = at == null ? null : dayGap(at, now), about = estimated ? '约 ' : ''
      const when = at == null ? (full ? `来源没有提供${verb}时间` : `${verb}时间未提供`) : over ? '已重置，等待更新' : days < 2 ? `${about}${dayText(at, now)}${estimated ? '' : ` ${clock(at)}`} ${verb}` : `${about}${longDate(at)} ${verb}，${about}${days} 天后`
      rows.push({ id: `${gameId}:${name}`, gameId, name, at: name === ROGUE ? 8e15 : at ?? Infinity, over, value: over ? null : value, total: over ? null : total, unit, when, old: !over && collectionState(part) === 'failed' ? `${readText(part, now)} 的数据` : '' })
    }
    if (gameId === 'wuthering_waves' && Array.isArray(snapshots.progress?.payload)) for (const item of snapshots.progress.payload) {
      const name = item.name || '', total = number(item.total) || null
      if ((PERIODIC.test(name) || full && name === ROGUE) && number(item.cur) != null && (total || item.cur)) add(snapshots.progress, /^冥歌海墟/.test(name) ? '冥歌海墟' : name.replace('·', ' '), item.cur, total, unitOf(name, total), item.refresh_at, /电台/.test(name) ? '结束' : '重置')
    }
    if (challenge?.payload) add(challenge, '战争回响', number(challenge.payload.stars), null, '星', challenge.payload.end_at, '结束', challenge.payload.end_estimated)
    const { monument, crisis } = card
    if (full && monument?.payload) add(monument, '影拓丰碑', number(monument.payload.passed), number(monument.payload.total), '关', monument.payload.end_at, '结束')
    if (full && number(crisis?.payload?.highest) != null) rows.push({ id: `${gameId}:危机合约`, gameId, name: '危机合约', at: Infinity, over: false, value: crisis.payload.highest, total: null, unit: '', when: '历史最高', old: collectionState(crisis) === 'failed' ? `${readText(crisis, now)} 的数据` : '' })
    return rows
  })
  return tiles.sort((a, b) => a.at === b.at ? 0 : a.at - b.at)
}

/** The few activities the server chose, and all that the calendar would list, so that both show the same pictures. */
export function nearEvents({ games, snapshots }, now, full = false) {
  const all = readEvents(games, snapshots), starts = event => event.start != null && event.start > now
  const shown = all.filter(event => event.shown).sort((a, b) => starts(b) - starts(a) || (starts(a) ? a.start : a.end) - (starts(b) ? b.start : b.end)).map(event => {
    const start = starts(event), time = start ? event.start : event.end, exact = start ? event.startExact : event.endExact, about = (start ? event.estimatedStart : event.estimatedEnd) ? '约 ' : ''
    const days = dayGap(time, now), verb = start ? '开始' : '截止', left = days < 2 ? `${['今天', '明天'][days]}${verb}` : start ? `${days} 天后开始` : about ? `${days} 天` : `还有 ${days} 天`
    if (full) return { ...event, when: `${about}${dayText(time, now)}${days < 2 ? `${exact ? ` ${clock(time)}` : ''} 截止` : `，还有 ${days} 天`}` }
    return { ...event, when: `${about}${longDate(time)}${exact && (start || days < 2) ? ` ${clock(time)}` : ''} ${verb}`, left: about + left }
  })
  // An address under several events is the cover of a version, which no event shows (render_snapshot._event_requests).
  const names = {}
  for (const event of all) for (const address of event.image_urls || []) (names[address] ||= new Set()).add(event.name)
  const pictured = event => event.own_images?.length || (event.image_urls || []).some(address => names[address].size === 1)
  const { groups, soon } = calendarContent(all, now, full), listed = [...groups.flatMap(group => [...group.large, ...group.small]), ...soon]
  // Only the pictures of what is shown were asked for; another event with one of its own takes no scene away.
  const waiting = [...listed, ...shown.filter(event => !listed.some(other => other.id === event.id))].filter(event => event.shown || !pictured(event))
  return { shown, listed: waiting, notes: sourceNotes(games, snapshots, now) }
}

/** One line about a pool: the pulls so far, the most that can still be needed, and what the plan can pay for. */
export function drawLine({ game_id: gameId, draw }, now, full = false) {
  const { state, count, hard, left, rarity, available, uncertain } = draw, known = state === 'exact' || state === 'manual', time = parseBeijingTime(draw.as_of)
  const since = known && time != null && dayGap(time, now) < 0 ? `（截至 ${longDate(time)}）` : state === 'manual' ? '（手动填写）' : ''
  const said = { exact: `已垫 ${count} 抽${since}`, manual: `已垫 ${count} 抽${since}`, lower_bound: `至少已垫 ${count} 抽，更早的记录缺失`, unknown: '抽卡记录不完整，算不出已垫多少抽',
    none: full ? '导入抽卡记录后显示' : '没有逐抽记录', failed: '抽卡记录读取失败', no_access: '没有接入鹰角通行证，看不到寻访记录' }[state]
  return {
    gameId, pool: draw.pool, used: known ? count : null, hard, left: known ? left : null,
    after: known ? `抽内必出${rarity === 'S' ? ' S' : rarity}` : { none: '没有记录', failed: '读取失败', no_access: '没有接入' }[state] || '保底未知',
    note: said + (available == null ? '' : `，现有资源${uncertain ? '至少' : ''}够抽 ${available} 次`),
  }
}
