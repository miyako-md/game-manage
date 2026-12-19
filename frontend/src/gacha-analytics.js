export function countText(value, status) {
  if (!Number.isSafeInteger(value) || value < 0) return '未知'
  if (status === 'exact') return String(value)
  return status === 'lower_bound' ? '≥' + value : '未知'
}

export function periodStats(pool, month) {
  const events = pool.events.filter(event => !month || (event.time?.slice(0, 7) || 'unknown') === month)
  const total = month ? pool.months[month] : pool.total
  let count = 0, sum = 0, min = Infinity, max = 0, hits = 0, misses = 0, streak = 0, longest = 0
  for (const { interval, up } of events) {
    if (Number.isSafeInteger(interval) && interval > 0) {
      count++
      sum += interval
      min = Math.min(min, interval)
      max = Math.max(max, interval)
    }
    if (up === true) hits++
    if (up === false) {
      misses++
      longest = Math.max(longest, ++streak)
    } else streak = 0
    // A missing interval breaks continuity with the next older event.
    if (!(interval > 0)) streak = 0
  }
  return {
    events, total, count, min: count ? min : null, max: count ? max : null,
    average: count ? Number((sum / count).toFixed(1)) : null,
    hits, misses, longest, missRate: hits + misses ? (100 * misses / (hits + misses)).toFixed(1) : null,
  }
}
