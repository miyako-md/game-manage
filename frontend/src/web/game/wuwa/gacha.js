import { countText } from '../../../gacha-analytics.js'
import { wuwaPools } from '../../../history-ocr.js'
import { gachaReason } from '../../../wuwa-gacha.js'
import { pityGauge, rarityTotals, recentGold } from '../../../wuwa-charts.js'
import { list, value } from '../../../wuwa-display.js'

export const PAGE = 50
export const KINDS = { aggregate: '五星汇总', archive: '逐抽和汇总的归档', per_draw: '逐抽记录' }
export const SOURCES = [['json_import', '逐抽记录或归档文件'], ['mcgf', 'mcgf 五星汇总'], ['xhh', 'xhh 五星汇总']]
export const rarityLabel = rarity => rarity === 'unknown' ? '稀有度未知' : `${rarity} 星`
export const rarityRows = pools => rarityTotals(pools).map(row => ({ label: rarityLabel(row.rarity), value: row.value }))
/** Names by pool number: the known pools and whatever the archive holds. */
export const poolNames = archive => ({ ...Object.fromEntries(wuwaPools.map((name, index) => [String(index + 1), name])), ...Object.fromEntries(list(archive?.pools).filter(pool => pool.pool != null && pool.name).map(pool => [pool.pool, pool.name])) })
export const poolList = (pools, names) => list(pools).map(pool => names[pool] || `卡池 ${pool}`).join('、')

/** One row per pool. The pity count is exact, a lower bound, or unknown; a limit exists only by the reader's own rule. */
export function poolRows(archive) {
  return list(archive?.pools).map(pool => ({
    id: String(pool.pool), name: pool.name || `卡池 ${pool.pool ?? '未知'}`, total: pool.total, gauge: pityGauge(pool.pity), left: pool.pity?.hard_pity_remaining ?? null, pity: countText(pool.pity?.count, pool.pity?.status),
    rarities: Object.entries(pool.rarity_distribution || {}).map(([rarity, count]) => ({ rarity, count, label: rarityLabel(rarity) })).sort((a, b) => (a.rarity === 'unknown') - (b.rarity === 'unknown') || Number(b.rarity) - Number(a.rarity)),
    basis: pool.pity?.rule_basis === 'user_configured' ? `按你设置的规则：${pool.pity.rule_version}` : '还没有设置这个卡池的保底规则', missing: list(pool.pity?.missing_requirements).map(gachaReason),
  }))
}
export const goldShare = archive => typeof archive?.total === 'number' && archive.total > 0 && typeof archive.gold_total === 'number' ? `${(archive.gold_total / archive.total * 100).toFixed(1)}%` : null
export const newestGold = archive => archive?.offset ? null : recentGold(archive?.gold, 1)[0]
export const hasNext = (archive, offset) => offset + PAGE < Math.max(archive.total || 0, archive.gold_total || 0, archive.aggregates?.total || 0)

// Record times stay on the clock of their source: only the layout changes, never the hour.
const TIME = /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})/
export function sourceTime(time) { const match = typeof time === 'string' ? time.match(TIME) : null; return match ? `${match[1]} ${match[2]}` : value(time) }
