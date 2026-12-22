import { computed, onScopeDispose, ref, watch } from 'vue'
import { requestJson } from '../../http-client.js'
import { calculatePlan, pools } from '../../draw-plan.js'

const PROVIDERS = { wuthering_waves: 'kuro', nte: 'tajiduo', endfield: 'hypergryph' }

/** The draw plan of each game's character. A plan belongs to one role and one authorization; answers for another are dropped. */
export function useDrawPlans({ cards, user, now, refreshing }) {
  const plans = ref({}), tickets = new Map()
  const sources = computed(() => Object.fromEntries(cards.value.filter(card => card.game_id === 'wuthering_waves' || card.capabilities.includes('gacha')).map(card => {
    const game = card.game_id, { account, role } = (game === 'endfield' ? card.entry.sources.hypergryph : card.entry) || {}
    const usable = user.value && account?.provider === PROVIDERS[game] && account.state === 'active' && role && account.roles?.some(row => row.role_id === role)
    return [game, usable ? { path: `/api/accounts/${encodeURIComponent(account.account_id)}/roles/${encodeURIComponent(role)}/draw-plan`, owner: [user.value, account.grant_id, account.version] } : null]
  })))
  async function read(game) {
    const source = sources.value[game], ticket = Symbol(game)
    tickets.set(game, ticket)
    if (!source) { delete plans.value[game]; return }
    plans.value[game] = { ...plans.value[game], state: 'loading' }
    try {
      const answer = await requestJson(source.path, { timeoutMs: 15000 })
      if (tickets.get(game) !== ticket) return
      if (!answer?.revision || !Object.hasOwn(answer, 'plan')) throw new Error()
      plans.value[game] = { state: 'ready', plan: answer.plan }
    } catch { if (tickets.get(game) === ticket) plans.value[game] = { state: 'failed' } }
  }
  watch(() => JSON.stringify(sources.value), (current, previous) => {
    const before = JSON.parse(previous || '{}')
    for (const game of Object.keys(PROVIDERS)) if (JSON.stringify(before[game]) !== JSON.stringify(sources.value[game])) { delete plans.value[game]; read(game) }
  }, { immediate: true, flush: 'sync' })
  watch(refreshing, (busy, before) => { if (!busy && before) for (const game of Object.keys(sources.value)) read(game) })
  onScopeDispose(() => tickets.clear())

  /** The first goal, the goals due within a day and what each pool could pay for. An unknown balance makes a lower bound, never a zero. */
  return computed(() => Object.entries(sources.value).map(([game, source]) => {
    const { state = source ? 'loading' : 'none', plan } = plans.value[game] || {}
    if (!plan) return { game, state: state === 'ready' ? 'empty' : state }
    const { available, uncertainPools, targets } = calculatePlan(game, plan, now.value), options = pools(game)
    const goals = plan.targets.map((goal, index) => ({ ...goal, ...targets[index], label: options.find(option => option.key === goal.pool)?.label })).filter(goal => !goal.invalid && !goal.expired)
    return { game, state: 'ready', goal: goals[0], ended: !!targets.length && !goals.length, urgent: goals.filter(goal => goal.deadline - now.value <= 86400000).sort((a, b) => a.deadline - b.deadline),
      capacity: options.map(({ key, label }) => ({ label, value: `${uncertainPools[key] ? '≥' : ''}${available[key]}` })) }
  }))
}
/** 还差 12 抽, 预算已够; with an unknown balance only a bound can be stated. */
export const gapText = goal => goal.gap <= 0 ? '预算已够' : goal.uncertain ? `最多还差 ${goal.gap} 抽，余额未校准` : `还差 ${goal.gap} 抽`
