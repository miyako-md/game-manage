import { nteRoleIcon, nteRewardIcon } from '../../../nte-icons.js'
import { roleArtwork } from '../../../game-visuals.js'
import { summaryFor } from '../../../dashboard.js'
import { dailyTasks } from '../../../overview-data.js'
import { collectionState } from '../../../snapshot-state.js'
import { countText } from '../../../gacha-analytics.js'
import { displayNteText, displayVehicleStat, nteItemLabel } from '../../../nte-display.js'
import { catalogRole, gachaRating, gachaView, gauge, officialPullIcon, roleBreakdown } from '../../../nte-charts.js'
import { displayRoleValue, roleId } from '../../../nte-roles.js'
import { levelBands } from '../../../wuwa-charts.js'
import { characterId, characterLabel } from '../../../character-search.js'
import { guideForCharacter } from '../../../guide-search.js'
import { staminaOf } from '../../app/stamina.js'

export const list = value => Array.isArray(value) ? value.filter(row => row && typeof row === 'object') : []
/** A value the source gave, or 未知. Zero is a value. */
export const show = value => displayRoleValue(value, '未知')
export const pair = (current, total) => `${show(current)} / ${show(total)}`
export const percent = row => row.known ? `${Math.round(row.pct)}%` : '—'

// --- Overview ------------------------------------------------------------------------------------
/** Stamina, and what is left of the day and the week. A reading that may be old never says 已满 or 已完成. */
export function staminaView(snapshots, { capabilities, expired, now }) {
  const snapshot = snapshots.stamina, payload = snapshot?.payload || {}
  const outdated = expired || collectionState(snapshot) === 'failed' || !!snapshot?.readError
  const tasks = dailyTasks([{ game_id: 'nte', display_name: '异环' }], { nte: snapshots }, now)
  const state = key => { const task = tasks.find(row => row.key === 'nte:' + key); return !task ? '' : task.pending || expired ? '上次读取的数据，待更新' : task.done ? (key === 'daily' ? '已完成' : '本周已用完') : '' }
  return {
    main: staminaOf(summaryFor({ game_id: 'nte', capabilities }, snapshots), { outdated, now }), readAt: payload.updated_at || snapshot?.fetched_at,
    rows: [{ name: '都市活力', ...gauge(payload.city_current, payload.city_maximum), state: '' }, { name: '日常活跃', ...gauge(payload.daily_activity, 100), state: state('daily') }],
    weekly: { value: payload.weekly_remaining == null ? '未提供' : `${show(payload.weekly_remaining)} 次`, state: state('weekly') },
  }
}

// --- Characters ----------------------------------------------------------------------------------
/** Names a row of the roster. A character without an id is known by its place only. */
export const roleKey = (role, roles) => roleId(role) ? `id:${roleId(role)}` : `row:${roles.indexOf(role)}`
export const rolePictures = role => [...roleArtwork(role), nteRoleIcon(role?.id), nteRoleIcon(role?.name)]
export function rosterStats(roles) {
  const { quality, element, averageLevel, maxLevel } = roleBreakdown(roles)
  return { averageLevel, maxLevel, charts: [['品质', quality], ['元素', element], ['等级', levelBands(roles)]].filter(([, rows]) => rows.length) }
}
export const options = (roles, field) => [...new Set(roles.map(role => role[field]).filter(value => typeof value === 'string' && value))].sort((a, b) => a.localeCompare(b, 'zh-CN'))

// The main attributes stay on the page at zero as well; every other zero is folded away.
const CORE = new Set(['生命值', '攻击力', '防御力', '暴击率', '暴击伤害', '充能效率', '环合强度'])
const isZero = value => typeof value === 'number' ? value === 0 : typeof value === 'string' && /^0+(?:\.0+)?%?$/.test(value.trim())
export function attributes(role) {
  const rows = list(role.properties), shown = rows.filter(row => CORE.has(row.name) || !isZero(row.value))
  return { shown, zero: rows.filter(row => !shown.includes(row)) }
}
/** The source names no awakening. A short leading title is its name; otherwise it is numbered. The effect text is never shown. */
export const awakenings = role => (Array.isArray(role.awaken_effects) ? role.awaken_effects : []).map((effect, index) => {
  const title = displayNteText(effect).split(/[\n：:]/)[0].trim()
  return !title || title.length > 12 || title.endsWith('待核验') ? `觉醒 ${index + 1}` : title
})
/** The equipped pieces under the names of the game. Broken rows are left out, an empty group too. */
export const pieceGroups = suit => [['core', '卡带'], ['pie', '驱动']].map(([key, label]) => ({ key, label, pieces: list(suit?.[key]) })).filter(group => group.pieces.length)

// --- Guides --------------------------------------------------------------------------------------
/** The guide of one character form. Material of another form with the same name is never used for it. */
export function guideOf(guides, id, roles) {
  const known = guideForCharacter('nte', guides, id)
  if (known) return known
  // One reviewed page covers both forms of the protagonist by its own words.
  if (['1046', '1051'].includes(id)) return guides.find(guide => guide.id === '主角·零' && guide.image_review && guide.source_id === 560562) || null
  // A new post can be older than the next catalog of ids.
  const role = roles.find(row => characterId(row) === id)
  const hits = guides.filter(guide => (guide.discovered || guide.image_review) && role?.name && [guide.name, ...(guide.aliases || [])].includes(role.name))
  return hits.length === 1 ? hits[0] : null
}
/** A character found only through the author's new post has no element or position yet. */
export const guideMeta = guide => guide.discovered ? '新帖' : [guide.element, guide.role].filter(Boolean).join(' · ')
export const guideCoverage = guide => guide.status === 'reviewed' ? '有摘要' : guide.partial_reviewed_at ? '部分摘要' : '只有原图'
const SUPPLEMENT = /^https:\/\/(?:www\.taptap\.cn\/moment\/\d+|shouyou\.3dmgame\.com\/gl\/\d+\.html)$/
export const supplementLinks = guide => [
  typeof guide.supplement_url === 'string' && SUPPLEMENT.test(guide.supplement_url) && ['补充来源', guide.supplement_url],
  guide.weapon_url === 'https://nteguide.com/zh/guides/nte-1-5-elyms-build-guide/' && ['弧盘出处', guide.weapon_url],
].filter(Boolean)
export const roleName = role => characterLabel('nte', role)

// --- Community statistics ------------------------------------------------------------------------
/** The community card: totals, pools, and every S pull it lists, newest first. It says nothing about the pity of now. */
export function communityView(payload) {
  const view = gachaView(payload, Infinity)
  // A pool sent without its records has unknown records, not none.
  const listed = list(payload?.pools).map(pool => Array.isArray(pool.details))
  const pulls = view.recent.map(row => ({ ...row, name: nteItemLabel(row.entry.item_id, row.entry.name), pity: Number.isFinite(row.entry.pity) && row.entry.pity >= 0 ? row.entry.pity : null, poolKey: Number(row.key.split(':')[0]) }))
  const ratings = [['超欧', 1], ['欧', 2], ['普通', 0], ['非', 3], ['超非', 4]].map(([label, code]) => ({ label, value: pulls.filter(row => row.entry.lucky_type === code).length })).filter(row => row.value)
  // A total is known when the source gives it, or when every pool has a count.
  const total = (given, field) => Number.isFinite(given) ? given : view.pools.length && view.pools.every(pool => pool[field] != null) ? view.pools.reduce((sum, pool) => sum + pool[field], 0) : null
  const unrated = pulls.filter(row => !gachaRating(row.entry) && row.entry.lucky_type !== 0).length
  return { ...view, totalDraws: total(payload?.total_draws, 'draws'), totalS: total(payload?.total_s, 'sCount'), pools: view.pools.map((pool, index) => ({ ...pool, listed: listed[index] })), pulls, ratings: unrated ? [...ratings, { label: '没有评价', value: unrated }] : ratings }
}
export const pullPictures = (entry, icons) => [icons.get(String(entry.item_id)), nteRewardIcon({ id: entry.item_id, name: entry.name }), officialPullIcon(entry.item_id)]

// --- Ledger --------------------------------------------------------------------------------------
/** 12 抽, ≥7 抽 or 未知. Only the imported ledger knows a pity. */
export function pityText(pity) { const text = countText(pity?.count, pity?.status); return text === '未知' ? text : `${text} 抽` }
/** How far the pity is towards the limit the reader set; null without a rule and a complete record. */
export function pityGauge(pity) {
  const { count, hard_pity_remaining: left } = pity || {}
  return pity?.status === 'exact' && Number.isInteger(count) && Number.isInteger(left) && left >= 0 && count + left > 0 ? { value: count, max: count + left } : null
}
// The mystery box has no identity per round, so the server takes no rule for it.
export const takesRule = pool_id => pool_id !== 'Gashapon_MysteryBox'
export const resetReward = pool_id => pool_id === 'Arc_MiracleBox' ? 'arc' : 'character'

// --- Property, vehicles and teams ----------------------------------------------------------------
export const OWNERSHIP = [['all', '全部状态'], ['owned', '已拥有'], ['unowned', '未拥有'], ['unknown', '状态未知']]
export const ownedText = value => value === true ? '已拥有' : value === false ? '未拥有' : '状态未知'
/** Houses list residents by id: the reader's own character first, then the public catalog. */
export function residentsOf(entry, roles) {
  return (Array.isArray(entry.resident_ids) ? entry.resident_ids : []).map(String).map(id => {
    const role = roles.find(row => roleId(row) === id), known = catalogRole(id)
    return { id, name: role?.name || known?.name || `角色 ${id}`, pictures: [...rolePictures(role), known?.icon] }
  })
}
export function filterEntries(entries, { search = '', ownership = 'all', roles = [] } = {}) {
  const query = search.trim().toLocaleLowerCase('zh-CN'), wanted = { owned: true, unowned: false, unknown: null }[ownership]
  return entries.filter(entry => {
    if (ownership !== 'all' && (wanted === null ? entry.owned != null : entry.owned !== wanted)) return false
    const words = [entry.name, entry.id, entry.description, ...residentsOf(entry, roles).map(row => row.name), ...list(entry.furniture).map(item => item.name)]
    return !query || words.filter(Boolean).join(' ').toLocaleLowerCase('zh-CN').includes(query)
  })
}
export const statText = stat => displayVehicleStat(stat)
