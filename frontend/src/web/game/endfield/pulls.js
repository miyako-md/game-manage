import { poolPace, recentSixStars, sixPullsParts } from '../../../endfield-gacha-summary.js'
import { gachaArtwork } from '../../../endfield-reports.js'
import { artOf } from './art.js'
import { categoryPity } from './gacha.js'

// Which rule of the draw plan belongs to a kind of pool. The others have none here.
const RULES = { E_CharacterGachaPoolType_Special: 'limited', E_CharacterGachaPoolType_Standard: 'standard', weapon: 'weapon' }
const capOf = (key, rules) => rules?.[RULES[key]]?.hard ?? null
function noteOf(category, pity) {
  if (!pity) return '记录还不够，不能确定垫了多少抽。'
  const banner = category.kind === 'weapon' ? `这是最近一期“${category.latest.label}”的抽数，每期重新计算。` : ''
  if (!pity.prefix) return banner || '从上一次六星到现在，记录是连续的。'
  return banner + (category.pending ? '还有记录没有同步完，实际抽数可能更多。' : category.gaps ? '记录中间有缺口，实际抽数可能更多。' : '更早的记录可能缺失，或含免费寻访，实际抽数可能更多。')
}

/** One entry per kind of pool: how many pulls since the last six-star, as far as the record proves it. */
export const rounds = (categories, rules) => categories.map(category => {
  const pity = categoryPity(category)
  return { key: category.key, label: category.label, count: pity?.count ?? null, least: !!pity?.prefix, cap: capOf(category.key, rules), average: poolPace(category).average, total: category.total ?? null, note: noteOf(category, pity) }
})

/** Every six-star of the record, newest first. */
export const topPulls = (pools, rules) => recentSixStars(pools).map(row => {
  const parts = sixPullsParts(row), item = row.pool_kind === 'weapon'
  return { name: row.name || '未知', vague: !row.name, item, count: parts?.count ?? null, least: !!parts?.prefix, cap: capOf(item ? 'weapon' : row.pool_key, rules), ...item ? { pictures: [gachaArtwork(row, 'weapon')].filter(Boolean) } : { pictures: artOf(row).figure, faces: artOf(row).faces, look: 'plate' } }
})
