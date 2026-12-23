import { DAY_MS, parseBeijingTime } from '../../../calendar.js'
import { bestRank, deepStars, deepZone, endLabel, otherZoneStars, towerFloors, towerTeam, towerTotals } from '../../../wuwa-charts.js'
import { count, list, stamp, value } from '../../../wuwa-display.js'

export const MODES = { tower: '逆境深塔', hologram: '战术全息', slash: '冥歌海墟' }
export const zoneName = zone => zone.difficulty_name || `难度 ${value(zone.difficulty)}`
export const teamOf = entry => list(entry?.role_list || entry?.roles)

/** The deep zone in short: its stars, full floors, the team of its deepest floor and the totals of the other zones. */
export function towerSummary(data, now) {
  const zone = deepZone(data?.difficulty_list), areas = list(zone?.tower_area_list)
  return { zone, areas, stars: towerTotals(areas), floors: towerFloors(zone), team: towerTeam(zone), others: otherZoneStars(data?.difficulty_list), ends: endLabel(data?.season_end_at, now) }
}
const HOUR = 3600000
const sameSeason = (a, b) => Math.abs(a - b) < HOUR
/**
 * The tower's seasons for the switch, the live one first: { key, end, live, data, readAt, got, cap }. A season is read
 * several times while it is played, and only its last reading counts. The source tells an end by a countdown, so the
 * ends of one season differ by moments. A saved season that has not ended is the live one, read before.
 */
export function towerSeasons(live, items, now) {
  const end = parseBeijingTime(live?.season_end_at), past = []
  const season = row => ({ ...row, key: row.live ? 'live' : String(row.end), ...deepStars(row.data) })
  for (const item of list(items)) {
    const at = parseBeijingTime(item.season || item.payload?.season_end_at), read = parseBeijingTime(item.observed_at)
    if (at == null || at > now || (end != null && sameSeason(at, end))) continue
    const known = past.find(row => sameSeason(row.end, at))
    if (!known) past.push({ end: at, live: false, data: item.payload, readAt: read })
    else if ((read ?? 0) > (known.readAt ?? 0)) Object.assign(known, { data: item.payload, readAt: read })
  }
  return [season({ end, live: true, over: end != null && end <= now, data: live || null, readAt: null }), ...past.sort((a, b) => b.end - a.end).map(season)]
}
/** The season right before the live one. When more than four weeks lie between, one may be missing, and none is called 上期. */
export function lastSeason([live, last]) {
  return last && live.end != null && live.end - last.end <= 29 * DAY_MS ? last : null
}
/** 本期, or the day a season ended; the year only when it is not this one. */
export function seasonName(season, now) {
  if (season.live && !season.over) return '本期'
  const [year, month, day] = stamp(season.end).slice(0, 10).split('-')
  return `${year === stamp(now).slice(0, 4) ? '' : `${year} 年 `}${Number(month)} 月 ${Number(day)} 日结束`
}
export const starsText = ({ got, cap }) => got == null ? '星数未知' : `${got}${cap == null ? '' : ` / ${cap}`} 星`
/** Stars of one floor. Without a cap from the source only the earned stars are named. */
export const floorStars = floor => floor.max_star == null ? `已得 ${value(floor.star)} 星` : `${value(floor.star)} / ${value(floor.max_star)} 星`
export const lacksCaps = zone => list(zone?.tower_area_list).some(area => list(area.floor_list).some(floor => floor.max_star == null))

/** The source lists every difficulty of a boss and writes a time of 0 where it has none. */
export function clearTime({ pass_time: time }) {
  if (time == null || time === '' || Number(time) === 0) return ''
  return Number(time) > 0 ? `${time} 秒` : String(time)
}
// So only a time or a team tells that a difficulty was cleared; without them nothing is claimed either way.
const cleared = record => !!clearTime(record) || teamOf(record).length > 0

/** Hologram records by boss, the hardest first; `best` is the hardest clear, null without one. Records without a name stay apart by their source. */
export function bossGroups(data) {
  const groups = new Map()
  for (const [source, records] of Object.entries(data?.challenge_info || {})) for (const record of list(records)) {
    const key = record.boss_name || `unknown:${source}`
    if (!groups.has(key)) groups.set(key, { key, name: record.boss_name || '未知首领', named: !!record.boss_name, records: [] })
    groups.get(key).records.push(record)
  }
  return [...groups.values()].map(group => ({ ...group, best: group.records.filter(cleared).reduce((best, record) => !best || Number(record.difficulty) > Number(best.difficulty) ? record : best, null), records: [...group.records].sort((a, b) => (Number(b.difficulty) || 0) - (Number(a.difficulty) || 0)) }))
}
export const slashZones = data => list(data?.difficulty_list).map(zone => ({ ...zone, name: zoneName(zone), best: bestRank(zone.challenge_list), challenges: list(zone.challenge_list) }))
export const halvesOf = challenge => list(challenge.half_list).map((half, index) => ({ name: half.half_name || `第 ${index + 1} 半场`, score: half.score, team: teamOf(half) }))

/** The three modes as rows of their cards (ModeCard.vue). */
export const towerRows = areas => areas.map((area, index) => ({ name: area.area_name || `区域 ${index + 1}`, text: area.star == null ? null : area.max_star == null ? String(area.star) : `${area.star} / ${area.max_star}`, unit: '星', value: area.star, max: area.max_star }))
export function hologramRows(bosses) {
  const won = bosses.filter(boss => boss.best), hardest = Math.max(...won.map(boss => Number(boss.best.difficulty)).filter(Number.isFinite))
  return won.length ? [{ name: '最高通关难度', text: Number.isFinite(hardest) ? `难度 ${hardest}` : null }, { name: '有通关记录的首领', text: `${won.length} / ${bosses.length}`, unit: '个', value: won.length, max: bosses.length }] : bosses.length ? [{ name: '来源列出的首领', text: String(bosses.length), unit: '个' }, { name: '通关时间和队伍', text: '未提供' }] : []
}
export const slashRows = zones => zones.map(zone => ({ name: zone.name, note: zone.best ? `最高评级 ${zone.best}` : '', text: zone.all_score == null ? null : [zone.all_score, zone.max_score].filter(score => score != null).map(count).join(' / '), value: zone.all_score, max: zone.max_score }))
