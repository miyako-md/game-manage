export function pityProblem(rules, states) {
  for (const [pool, state] of Object.entries(states ?? {})) {
    const rule = rules?.[pool]
    if (!rule || !state) continue
    const valid = (n, cap) => Number.isInteger(n) && n >= 0 && n < cap && n % rule.step === 0
    const range = cap => '0 至 ' + (cap - rule.step) + (rule.step === 10 ? ' 的整十数' : ' 的整数')
    if (!valid(state.pity, rule.hard)) return rule.label + '垫抽请填 ' + range(rule.hard)
    if (rule.fields.includes('progress')) {
      const progress = state.progress ?? 0
      if (!valid(progress, rule.cap)) return rule.label + '进度请填 ' + range(rule.cap)
      if (pool === 'weapon' && !state.used && state.pity > progress) return rule.label + '垫抽不能超过进度'
    }
  }
  return ''
}

export function percent(n) {
  if (!Number.isFinite(n)) return '未知'
  if (n > 0 && n < 0.0001) return '<0.01%'
  if (n < 1 && n > 0.9999) return '>99.99%'
  return Number((n * 100).toFixed(2)) + '%'
}
