import { countText, periodStats } from '../../../gacha-analytics.js'
import { poolLabel } from '../../../nte-gacha-api.js'
import { nteRewardIcon } from '../../../nte-icons.js'
import { nteArt } from '../../app/art.js'
import { cityOf } from './role-art.js'
import { ROW } from '../../tools/pulls.js'
import { list, pullPictures, resetReward, rolePictures } from './model.js'

// Which rule of the draw plan belongs to a pool of the ledger. The mystery box has no rule and no count of its own.
const RULES = { Lottery_LimitedCharacter: 'limited', Lottery_Permanent: 'standard', Arc_MiracleBox: 'weapon' }
const NOTES = { exact: '按你导入的记录计算，之后的抽卡没有计入。', lower_bound: '导入的记录里还没有上一次 S 级，实际抽数可能更多。' }

/** One entry per imported pool whose count is known, limited characters first. The community statistics never enter here. */
export function rounds(summary, own, rules) {
  const order = Object.keys(RULES)
  return list(summary?.pools).filter(pool => RULES[pool.pool_id] && countText(pool.pity?.count, pool.pity?.status) !== '未知').sort((a, b) => order.indexOf(a.pool_id) - order.indexOf(b.pool_id)).map(({ pool_id, pity }) => {
    const stats = list(summary.analytics?.pools).find(pool => pool.id === pool_id)
    return { key: pool_id, label: poolLabel(pool_id), count: pity.count, least: pity.status === 'lower_bound', cap: list(own).find(rule => rule.pool_id === pool_id)?.s_hard_pity ?? rules?.[RULES[pool_id]]?.hard ?? null, average: stats ? periodStats(stats).average : null, total: stats && countText(stats.total, stats.coverage) !== '未知' ? stats.total : null, note: NOTES[pity.status] }
  })
}

/** What the community tells instead of a count: the average per S of every pool that has one. */
export const averages = view => view.pools.filter(pool => pool.average != null).map(pool => ({ key: String(pool.key), label: pool.name, average: Number(pool.average.toFixed(1)), cap: pool.guarantee, total: pool.draws, got: pool.sCount }))

const street = name => ({ look: 'poster', backdrop: cityOf(name) })
/** The S pulls the community lists. Without a limit of the pool, its own rating says how lucky one was. */
export const communityPulls = (view, icons) => view.pulls.map(row => {
  const item = /^fork_/.test(String(row.entry.item_id ?? '')), art = nteArt(row.name)
  return { name: row.name, vague: row.name === '名称待核验', item, count: row.pity, cap: row.guarantee, luck: row.guarantee ? undefined : { short: 'early', long: 'late' }[row.tone], ...item ? { pictures: [art, ...pullPictures(row.entry, icons)].filter(Boolean) } : { pictures: [art].filter(Boolean), faces: pullPictures(row.entry, icons), ...street(row.name) } }
})

/** The reader's own S characters, for a page without any pull to show. */
export const ownedCards = (roles, limit = ROW) => list(roles).filter(role => role.quality === 'S' && nteArt(role.name)).slice(0, limit).map(role => ({ name: role.name, note: role.awaken_level == null ? '' : `觉醒 ${role.awaken_level}`, pictures: [nteArt(role.name)], faces: rolePictures(role), ...street(role.name) }))
/** The S pulls of the imported ledger, for an account the community card lists none for. */
export const ledgerPulls = (summary, rules) => list(summary?.analytics?.pools).flatMap(pool => list(pool.events).map(event => {
  const item = resetReward(pool.id) === 'arc', art = nteArt(event.name), icon = nteRewardIcon({ name: event.name })
  return { name: event.name || '名称待核验', vague: !event.name, item, count: event.interval > 0 ? event.interval : null, cap: rules?.[RULES[pool.id]]?.hard ?? null, time: event.time || '', ...item ? { pictures: [art, icon].filter(Boolean) } : { pictures: [art].filter(Boolean), faces: [icon].filter(Boolean), ...street(event.name) } }
})).sort((a, b) => b.time.localeCompare(a.time))
