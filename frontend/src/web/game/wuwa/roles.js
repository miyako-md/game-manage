import { normalizeSearch, searchCharacters } from '../../../character-search.js'
import { roleArtwork } from '../../../game-visuals.js'
import { newestFirst } from '../../../role-order.js'
import { list, starCount, value } from '../../../wuwa-display.js'
import { characterIcon } from '../../../wuwa-icons.js'

export const SORTS = [['newest', '从新到旧'], ['level', '等级优先'], ['chain', '共鸣链优先'], ['total_skill_level', '技能总等级优先']]
/** What a star is kept under; '' when the source gave no number. */
export const starId = role => role?.role_id == null ? '' : String(role.role_id).trim()
export const skillTotal = role => role.extra?.total_skill_level
export const portraitOf = role => [...roleArtwork(role), characterIcon(role.role_id)].filter(Boolean)
/** ★★★★★, or the source's own wording when it is not a usual rarity. */
export const starsText = level => starCount(level) ? '★'.repeat(starCount(level)) : `${value(level)} 星`
export const choicesOf = (roles, key) => [...new Set(roles.map(role => role[key]).filter(item => item != null && item !== ''))]

/** The roles a filter leaves, best match first while searching. An unknown value sorts last. */
export function filterRoles(roles, { search = '', attribute = '', weapon = '', rarity = '', sort = 'newest' }) {
  const matches = normalizeSearch(search) ? new Map(searchCharacters('wuthering_waves', search, roles).map(item => [item.entry, item.score])) : null
  const read = role => (sort === 'total_skill_level' ? skillTotal(role) : role[sort]) ?? -1
  return roles.filter(role => (!matches || matches.has(role)) && (!attribute || role.attribute === attribute) && (!weapon || role.weapon === weapon) && (!rarity || String(role.star_level) === rarity))
    .sort((a, b) => (matches ? matches.get(a) - matches.get(b) : 0) || (sort === 'newest' ? newestFirst('wuthering_waves')(a, b) : read(b) - read(a)))
}

/** Stat rows with their place in the source list, because a score names them by it: `main_props:<row>`. */
export const statRows = rows => Array.isArray(rows) ? rows.flatMap((row, index) => row && typeof row === 'object' ? [{ name: row.attribute_name || '未知词条', value: value(row.attribute_value), index }] : []) : []
/** [name, value] pairs when a list holds nothing but named values, else null, so that no field is lost. */
export function attributePairs(rows) {
  const all = list(rows)
  return all.length && all.every(row => row.attribute_name != null && Object.keys(row).every(key => ['attribute_name', 'attribute_value', 'icon_url'].includes(key))) ? all.map(row => [row.attribute_name, value(row.attribute_value)]) : null
}
