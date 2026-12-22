import { computed } from 'vue'
import { bannerGroups, gachaPools, gachaView, isGachaGift, kindSummary, poolCategories, poolPace, poolTotal, pullRuler, rarityShares, sixPullsParts, syncStatus } from '../../../endfield-gacha-summary.js'
import { pityParts, pullDay } from '../../../endfield-gacha-api.js'
import { rows } from '../../../endfield-reports.js'
import { useSources } from './sources.js'

/** The draw record of the Hypergryph character. Operator headhunting and weapon requisition are never added together. */
export function useGacha() {
  const sources = useSources(), { hypergryph, snapshotOf } = sources
  const account = computed(() => snapshotOf('hypergryph', 'account')), gacha = computed(() => snapshotOf('hypergryph', 'gacha'))
  const reading = computed(() => [account.value, gacha.value].some(snapshot => snapshot?.reading && snapshot.payload == null))
  // An empty answer is “not read yet”, not a mismatch; an expired authorization still has to be named.
  const usable = computed(() => gacha.value?.payload != null || /expired/.test(`${gacha.value?.state} ${gacha.value?.poll_status?.state}`) ? gacha.value : null)
  const view = computed(() => gachaView({ snaps: { account: account.value, gacha: usable.value }, cloudAccount: hypergryph.value?.account, cloudRole: hypergryph.value?.role }))
  const summary = computed(() => view.value.snapshot?.payload?.schema_version === 1 ? view.value.snapshot.payload : null)
  const report = computed(() => summary.value?.report?.schema_version === 1 ? summary.value.report : null)
  const pools = computed(() => gachaPools(summary.value))
  const kinds = computed(() => ['character', 'weapon'].map(kind => kindSummary(pools.value, kind)).filter(Boolean))
  return { ...sources, reading, view, snapshot: gacha, summary, report, pools, kinds, categories: computed(() => poolCategories(pools.value)), status: computed(() => syncStatus(summary.value, report.value)) }
}

export const failedPools = summary => rows(summary?.errors).filter(item => item && typeof item.label === 'string')
/** Why a number may be a lower bound: the known gaps of the record, in words. */
export function gapText(report, pools) {
  const gaps = report?.gaps ?? poolTotal(pools, 'gaps')
  return gaps == null ? '记录缺口的数量未知。' : gaps ? `已知有 ${gaps} 处记录缺口。` : ''
}

/** ≥ marks a known minimum; a minimum of zero proves nothing and reads as unknown. */
export const countLabel = parts => parts ? `${parts.prefix}${parts.count}` : '未知'
/** Each weapon banner keeps its own count, so the weapon category shows that of its newest banner. */
export const categoryPity = category => pityParts((category.kind === 'weapon' ? category.latest : category)?.since_last_six)
export const dayRange = item => Number.isFinite(item?.oldest_at) && Number.isFinite(item?.newest_at) ? `${pullDay(item.oldest_at)}至${pullDay(item.newest_at)}` : ''

/** Everything the detail of one category shows. Bars share one ruler per kind: the longest recorded six-star. */
export function categoryView(category, pools) {
  const banners = bannerGroups(category), split = banners.length > 1, pace = poolPace(category), ruler = pullRuler(pools, category.kind)
  // Unknown rarity is listed unless it is a plain zero. Draws of unstated rarity stay as empty track.
  const shares = rarityShares(category).filter(part => part.field !== 'unknown_rarity' || part.count !== 0)
  const row = item => {
    const parts = sixPullsParts(item)
    return { item, name: item.name || '未知', text: parts ? `${countLabel(parts)} 抽` : '抽数未知', least: item.status === 'lower_bound', width: parts && ruler ? Math.min(100, parts.count / ruler * 100) : 0,
      banner: !split && item.pool_name && item.pool_name !== category.label ? item.pool_name : '', tag: item === pace.fastest ? '最快' : item === pace.slowest ? '最慢' : '' }
  }
  return { category, split, pace, ruler, shares, range: dayRange(category), pity: categoryPity(category),
    banners: (split ? banners : [{ ...banners[0], key: 'all', history: category.history }]).map(group => ({ key: group.key, name: group.name || '未命名卡池', range: dayRange(group), pity: group.pity ? pityParts(group.pity) : null,
      total: group.total, six_star: group.six_star, five_star: group.five_star, rows: rows(group.history).map(row), missing: group.six_star > group.history?.length ? group.six_star - group.history.length : 0 })) }
}

/** Record rows carry their kind; older ones only show it through a weapon pool key. */
export const recordKind = row => ['weapon', 'character'].includes(row.kind) ? row.kind : String(row.pool_key || '').startsWith('weapon:') ? 'weapon' : 'character'
export const isUnverified = row => recordKind(row) === 'weapon' && row.record_kind !== 'draw' && !isGachaGift(row)
export const recordTag = row => isGachaGift(row) ? row.reward_label || '额外奖励' : isUnverified(row) ? '类型待核验' : row.is_free ? '免费' : ''
