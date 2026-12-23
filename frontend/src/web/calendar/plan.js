import { DAY_MS, browserCalendarPosition } from '../../calendar.js'
import { timeLeft } from './model.js'

// The schedule in pixels, so that a name can be put beside a bar too short for it and two events that never meet can share a row.
export const DAY_WIDTH = 26
const GAP = 8, PADDING = 28, SLIVER = 6
/** An end that was never published fades out after these days; an unknown start fades in over as many pixels. */
const OPEN_DAYS = 18, FADE = 40

// Close enough to decide where a name fits. Chinese characters are square, the rest is about half as wide.
const textWidth = (text, size) => [...text].reduce((sum, letter) => sum + (letter.codePointAt(0) > 0x2e7f ? 1 : 0.58), 0) * size

/** Running by what ends first, then no known end, then not begun, then for good, then over. */
export function order({ geometry: { start, end, permanent } }, now) {
  if (end != null && end <= now) return [4, -end]
  if (start != null && start > now) return [2, start]
  return permanent ? [3, start] : end == null ? [1, -start] : [0, end]
}

/** Where one event is drawn. `left` and `width` hold the bar and any words beside it; the bar's own numbers count from `left`. */
export function placeEvent(event, { range, now, day = DAY_WIDTH, art = 96, view = 1200 }) {
  const { start, end, permanent } = event.geometry, total = range.days.length * day, x = time => browserCalendarPosition(time, range) / 100 * total
  const open = end == null && !permanent, unbegun = start == null
  const from = unbegun ? Math.min(now, end) - 3 * DAY_MS : start, to = permanent ? range.end : open ? Math.min(range.end, Math.max(start, now) + OPEN_DAYS * DAY_MS) : end
  // An event outside the days on show keeps a sliver at the edge it lies beyond.
  const a = Math.min(Math.max(0, x(from)), total - SLIVER), b = Math.max(Math.min(total, x(to)), a + SLIVER)
  const words = timeLeft(event, now), pad = unbegun ? Math.min(FADE, b - a) : 0
  // Words beside a bar end while they are still on a narrow screen; inside one they need room for a few characters.
  const need = Math.min(280, view * 0.55, Math.max(textWidth(event.name || '未命名活动', 14.5) + 6, textWidth(words, 12.5)) + PADDING)
  const inside = b - a - pad - art >= Math.min(need, 176, view * 0.4), side = inside ? 'in' : total - b >= need || total - b >= a ? 'right' : 'left'
  const beside = inside ? 0 : Math.min(need, side === 'right' ? total - b : a), left = side === 'left' ? a - beside : a
  return {
    event, words, side, pad, left, width: b - a + beside, barLeft: a - left, barWidth: b - a,
    cutStart: x(from) < 0 || unbegun, cutEnd: permanent || open || x(to) > total,
    // How much of an open bar is solid, from its own start.
    fade: open ? Math.max(0, Math.min(b - a, x(Math.max(start, now) + 2 * DAY_MS) - a)) : null,
  }
}

/**
 * One game's events in as few rows as they need. `soon` counts the leading rows that must stay on show, because
 * something in them surely ends within three days; `loose` has the events without a usable date.
 */
export function planLane(events, options) {
  const dated = events.filter(event => ['range', 'point'].includes(event.geometry.kind)), rows = []
  const ranked = dated.map(event => [event, order(event, options.now)]).sort(([, a], [, b]) => a[0] - b[0] || a[1] - b[1])
  for (const [event] of ranked) {
    const bar = placeEvent(event, options), row = rows.find(row => row.every(other => bar.left >= other.left + other.width + GAP || other.left >= bar.left + bar.width + GAP))
    if (row) row.push(bar); else rows.push([bar])
  }
  const urgent = ({ event }) => !event.estimated && event.geometry.end != null && event.geometry.end > options.now && event.geometry.end - options.now <= 3 * DAY_MS
  // Read from the left, by eye and by keyboard.
  return { rows: rows.map(row => row.sort((a, b) => a.left - b.left)), soon: rows.findLastIndex(row => row.some(urgent)) + 1, loose: events.filter(event => !dated.includes(event)) }
}

/** The rows on show while a game is folded, and how many events that leaves out. One more row takes no more room than the button would. */
export function foldLane({ rows, soon, loose }, limit) {
  const kept = Math.max(limit, soon)
  if (rows.length <= kept + 1) return { rows, loose, hidden: 0 }
  return { rows: rows.slice(0, kept), loose: [], hidden: rows.slice(kept).flat().length + loose.length }
}
