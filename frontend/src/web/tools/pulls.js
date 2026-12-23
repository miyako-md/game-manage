// The first screen of the draw pages: the count of now on the left, the latest top pulls on the right.
// The games tell different things, so game/*/pulls.js builds these small shapes from its own source.

/** What a pool still allows. A lower bound holds here too: with at least 34 drawn, at most 46 of 80 are left. */
export const leftOf = (count, cap) => Number.isInteger(count) && Number.isInteger(cap) && count >= 0 && count < cap ? cap - count : null

/** 'early' or 'late' against the limit of the pool. A known minimum can be late but never proves an early one. */
export function luckOf({ count, least, cap }) {
  if (!(count > 0) || !(cap > 0)) return ''
  return count >= Math.round(cap * 0.78) ? 'late' : !least && count <= cap * 0.44 ? 'early' : ''
}

/** As many cards as the widest screen has room for; a narrower one cuts the row off. */
export const ROW = 12
/**
 * The cards of one row out of all pulls, newest first: characters lead, and weapons only fill what is left,
 * each of them once, so that the row is never the same picture five times. `vague` names come last.
 */
export function cardsOf(rows, limit = ROW) {
  const people = rows.filter(row => !row.item && !row.vague), seen = new Set()
  const things = [...rows.filter(row => row.item && !row.vague), ...rows.filter(row => row.vague)].filter(row => !seen.has(row.name) && seen.add(row.name))
  return [...people, ...things].slice(0, limit)
}

/** The chosen pool, else the first one whose count is known. */
export const roundOf = (rounds, key) => rounds.find(row => row.key === key) || rounds.find(row => row.count != null) || rounds[0]
/** The two figures under the ring: what is known best, and nothing in place of the unknown. */
export function figuresOf(round, average = '已有记录平均') {
  const left = leftOf(round.count, round.cap)
  return [left != null && ['最多还要', left, '抽'], round.average != null && [average, round.average, '抽'], round.total != null && ['记录到', round.total, '抽']].filter(Boolean).slice(0, 2)
}
