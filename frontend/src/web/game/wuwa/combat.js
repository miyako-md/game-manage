import { bestRank, deepZone, endLabel, otherZoneStars, towerFloors, towerTeam, towerTotals } from '../../../wuwa-charts.js'
import { list, value } from '../../../wuwa-display.js'

export const MODES = { tower: '逆境深塔', hologram: '战术全息', slash: '冥歌海墟' }
export const zoneName = zone => zone.difficulty_name || `难度 ${value(zone.difficulty)}`
export const teamOf = entry => list(entry?.role_list || entry?.roles)

/** The deep zone in short: its stars, full floors, the team of its deepest floor and the totals of the other zones. */
export function towerSummary(data, now) {
  const zone = deepZone(data?.difficulty_list), areas = list(zone?.tower_area_list)
  return { zone, areas, stars: towerTotals(areas), floors: towerFloors(zone), team: towerTeam(zone), others: otherZoneStars(data?.difficulty_list), ends: endLabel(data?.season_end_at, now) }
}
/** Stars of one floor. Without a cap from the source only the earned stars are named. */
export const floorStars = floor => floor.max_star == null ? `已得 ${value(floor.star)} 星` : `${value(floor.star)} / ${value(floor.max_star)} 星`
export const lacksCaps = zone => list(zone?.tower_area_list).some(area => list(area.floor_list).some(floor => floor.max_star == null))

/** Hologram records by boss, the hardest clear first. Records without a name stay apart by their source. */
export function bossGroups(data) {
  const groups = new Map()
  for (const [source, records] of Object.entries(data?.challenge_info || {})) for (const record of list(records)) {
    const key = record.boss_name || `unknown:${source}`
    if (!groups.has(key)) groups.set(key, { key, name: record.boss_name || '未知首领', named: !!record.boss_name, records: [] })
    groups.get(key).records.push(record)
  }
  return [...groups.values()].map(group => ({ ...group, best: group.records.reduce((best, record) => Number(record.difficulty) > Number(best.difficulty) ? record : best), records: [...group.records].sort((a, b) => (Number(b.difficulty) || 0) - (Number(a.difficulty) || 0)) }))
}
export const slashZones = data => list(data?.difficulty_list).map(zone => ({ ...zone, name: zoneName(zone), best: bestRank(zone.challenge_list), challenges: list(zone.challenge_list) }))
export const halvesOf = challenge => list(challenge.half_list).map((half, index) => ({ name: half.half_name || `第 ${index + 1} 半场`, score: half.score, team: teamOf(half) }))
