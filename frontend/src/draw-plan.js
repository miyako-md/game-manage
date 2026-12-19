const games = {
  wuthering_waves: {
    price: 160,
    resources: {currency:'星声', limited:'浮金波纹', standard:'唤声涡纹', weapon:'铸潮波纹', moon:'月相'},
    pools: {limited:'活动角色', standard:'常驻角色 / 武器', weapon:'活动武器'},
  },
  nte: {
    price: 160,
    resources: {currency:'环石', limited:'质实骰子', standard:'捏造骰子', weapon:'三重钥匙'},
    pools: {limited:'限定角色', standard:'常驻角色', weapon:'弧盘'},
  },
  endfield: {
    price: 500,
    resources: {currency:'嵌晶玉', limited:'特许寻访凭证', standard:'常驻寻访凭证', weapon:'武库配额'},
    pools: {limited:'特许干员', standard:'常驻干员', weapon:'武器申领'},
  },
}

const choices = labels => Object.entries(labels).map(([key,label]) => ({key,label}))
export const resources = game => choices(games[game].resources)
export const pools = game => choices(games[game].pools)

export function createPlan() {
  return {
    balances: {currency:null, limited:null, standard:null, weapon:null, moon:null},
    calibratedAt: null, useMoon: false, targets: [], income: [],
  }
}

function quantity(value) {
  if (typeof value === 'string' && /^\d+$/.test(value)) value = Number(value)
  return Number.isSafeInteger(value) && value >= 0 ? value : null
}

// Fix pull counts in priority order. Check feasibility in deadline order:
// later receipts can release cash for earlier deadlines without reducing
// any higher-priority goal's allocation.
function allocator(initial, receipts, price, isQuota, isBatch) {
  const commitments = []
  function feasible() {
    const funds = { ...initial }
    let i = 0
    for (const {pool, deadline, pulls} of commitments) {
      while (i < receipts.length && receipts[i].at <= deadline) {
        const row = receipts[i++]
        funds[row.resource] += row.amount
      }
      if (isQuota(pool)) {
        funds.weapon -= pulls / 10 * 1980
        if (funds.weapon < 0) return false
      } else {
        // Using dedicated tickets first leaves shared currency flexible.
        const tickets = Math.min(funds[pool], pulls)
        funds[pool] -= tickets
        funds.currency -= (pulls - tickets) * price
        if (funds.currency < 0) return false
      }
    }
    return true
  }
  return (pool, deadline, required) => {
    const goal = {pool, deadline, pulls:required}
    commitments.push(goal)
    commitments.sort((a,b) => a.deadline - b.deadline)
    if (feasible()) return required
    const step = isBatch(pool) ? 10 : 1
    let low = 0, high = required / step
    while (high - low > 1) {
      const mid = Math.floor((low + high) / 2)
      goal.pulls = mid * step
      if (feasible()) low = mid
      else high = mid
    }
    goal.pulls = low * step
    return goal.pulls
  }
}

export function calculatePlan(game, plan, now = Date.now()) {
  const config = games[game]
  const {balances, income} = plan
  const useMoon = game === 'wuthering_waves' && plan.useMoon
  const isQuota = pool => game === 'endfield' && pool === 'weapon'
  const isBatch = pool => (game === 'nte' || game === 'endfield') && pool === 'weapon'
  const value = key => quantity(balances[key])
  const shared = (value('currency') ?? 0) + (useMoon ? value('moon') ?? 0 : 0)
  let sharedUnknown = value('currency') == null || !!(useMoon && value('moon') == null)
  const available = {}, uncertainPools = {}
  for (const pool of Object.keys(config.pools)) {
    const balance = value(pool) ?? 0
    available[pool] = isQuota(pool) ? Math.floor(balance / 1980) * 10 : balance + Math.floor(shared / config.price)
    if (isBatch(pool)) available[pool] -= available[pool] % 10
    uncertainPools[pool] = value(pool) == null || (!isQuota(pool) && sharedUnknown)
  }

  const initial = {currency:shared, limited:value('limited') ?? 0, standard:value('standard') ?? 0, weapon:value('weapon') ?? 0}
  const receipts = []
  for (const {resource, at, amount} of income) {
    if (!Number.isSafeInteger(at) || at <= now || !quantity(amount)) continue
    const key = resource === 'moon' && useMoon ? 'currency' : resource
    if (Object.hasOwn(initial, key)) receipts.push({resource:key, at, amount:quantity(amount)})
  }
  receipts.sort((a,b) => a.at - b.at)
  const stock = allocator(initial, [], config.price, isQuota, isBatch)
  const forecast = allocator(initial, receipts, config.price, isQuota, isBatch)
  const targets = plan.targets.map(({name, pool, deadline, pulls}) => {
    const count = quantity(pulls)
    const invalid = !name?.trim() || !count || !Object.hasOwn(config.pools, pool)
      || !Number.isSafeInteger(deadline) || deadline <= 0
    const expired = !invalid && deadline <= now
    const quota = isQuota(pool)
    const required = invalid ? 0 : isBatch(pool) ? Math.ceil(count / 10) * 10 : count
    const uncertain = uncertainPools[pool] || (!quota && sharedUnknown)
    if (invalid || expired) return {invalid, expired, uncertain, required, current:0, projected:0, gap:0}

    // Missing dedicated tickets may free up currency for lower priorities.
    if (!quota && value(pool) == null) sharedUnknown = true
    const current = stock(pool, deadline, required)
    const projected = forecast(pool, deadline, required)
    return {invalid, expired, required, current, projected, gap:required - projected, uncertain}
  })
  return {available, targets, uncertainPools, uncertain:Object.values(uncertainPools).some(Boolean)}
}
