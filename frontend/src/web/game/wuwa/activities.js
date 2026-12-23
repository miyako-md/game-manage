import { percentOf } from '../../../dashboard.js'
import { endLabel } from '../../../wuwa-charts.js'
import { fieldLabels } from '../../../wuwa-display.js'

const countable = value => value == null || typeof value === 'number'
/** Names of limits that do not follow the usual max_<name>. */
const LIMITS = { card_num: 'card_total_num', exp: 'next_exp' }

/**
 * The sections of the activity page. They arrive under any key, so only what clearly is “so many of so
 * many” becomes a progress row: { count, total }, or a number beside its limit. The rest stays a field.
 */
export function activitySections(sections, now) {
  return Object.entries(sections || {}).sort((a, b) => (a[1]?.sort ?? 999) - (b[1]?.sort ?? 999)).map(([key, raw]) => {
    const section = raw && typeof raw === 'object' ? raw : {}
    const rows = Object.entries(section).flatMap(([name, value]) => {
      const label = fieldLabels[name] || name, row = (current, limit) => [{ key: name, label, value: current, max: limit, percent: percentOf(current, limit) }]
      if (value && typeof value === 'object' && !Array.isArray(value) && typeof value.count === 'number' && typeof value.total === 'number' && value.total > 0) return row(value.count, value.total)
      const limit = `max_${name}` in section ? `max_${name}` : LIMITS[name] || `max_${name}`
      if (name.startsWith('max_') || !(limit in section) || !countable(value) || !countable(section[limit]) || (value == null && section[limit] == null)) return []
      return row(value, section[limit])
    })
    // A level or rank with a row of its own is not said twice.
    const alone = name => section[name] != null && typeof section[name] !== 'object' && !rows.some(row => row.key === name)
    const facts = [alone('level') && `等级 ${section.level}`, typeof section.level_name === 'string' && section.level_name, alone('rank') && `评级 ${section.rank}`].filter(Boolean)
    return { key, section, title: section.title || '未命名玩法', rows, facts, ends: typeof section.end_time === 'string' ? endLabel(section.end_time, now) : null }
  })
}
