import { DAY_MS, parseBeijingTime } from './calendar.js'
import { storedObject } from './preference-sync.js'

export const modules = {
  hero: '主卡', tasks: '日常进度', games: '游戏状态', deadlines: '活动截止',
  gacha: '抽卡概况', events: '近期活动', news: '公告与资讯',
}

// Only manually created items use this schedule. Source-provided reset times win for official progress.
export function cycle(now, daily) {
  const day = Math.floor((now + 4 * 3600000) / DAY_MS)
  return daily ? day : Math.floor((day + 3) / 7) // Jan 1 1970 was a Thursday.
}

export function customTasks(items, now) {
  return items.map(item => ({ ...item, key: 'custom:' + item.id, custom: true,
    done: item.checked === cycle(now, item.daily) }))
}

export function ordered(games, order) {
  const rank = id => order.includes(id) ? order.indexOf(id) : Infinity
  return [...games].sort((a,b) => rank(a.game_id) - rank(b.game_id))
}

export function reorder(games, index, step) {
  const ids = games.map(game => game.game_id)
  const target = index + step
  if (ids[index] && ids[target]) ids.splice(target, 0, ...ids.splice(index, 1))
  return ids
}

export const overviewStorageKey = scope => 'gm-overview-v1:' + (scope ? 'cloud:' + scope : 'local')
const strings = values => Array.isArray(values) ? values.filter(x => typeof x === 'string') : []
export function loadPreferences(scope, storage) {
  try {
    const raw = JSON.parse((storage || globalThis.localStorage).getItem(overviewStorageKey(scope)) || '{}')
    const tasks = Array.isArray(raw.tasks) ? raw.tasks.filter(t => typeof t?.id === 'string' &&
      typeof t.name === 'string' && t.name.trim() && typeof t.daily === 'boolean') : []
    return { order: strings(raw.order), hidden: strings(raw.hidden).filter(k => Object.hasOwn(modules,k)), tasks }
  } catch {
    return { order: [], hidden: [], tasks: [] }
  }
}

/** What is stored now, for applying one change to; `current` when nothing usable is stored. */
export const latestPreferences = (scope, current, storage) =>
  storedObject(overviewStorageKey(scope), storage) ? loadPreferences(scope, storage) : current

export function savePreferences(scope, prefs, storage) {
  try {
    const target = storage || globalThis.localStorage
    target.setItem(overviewStorageKey(scope), JSON.stringify(prefs))
    return true
  } catch {
    return false
  }
}

const expired = value => ['expired','auth_expired'].includes(value)
export function expiredAccess(auth, snaps = {}) {
  return expired(auth?.state) || Object.entries(snaps).some(([cap,snap]) =>
    !['news','announcement','events','teams'].includes(cap) &&
    [snap?.state, snap?.poll_status?.state, snap?.error_kind, snap?.poll_status?.error_kind].some(expired))
}

export function refillAt(summary, now) {
  const at = parseBeijingTime(summary.expectedFullAt)
  if (summary.stale || summary.value == null || summary.maximum == null ||
      summary.value < 0 || summary.value >= summary.maximum || at == null || at <= now) return null
  return at
}
