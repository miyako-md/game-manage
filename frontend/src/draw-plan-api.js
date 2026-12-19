import { getAccountScope, isCloudMode, requestJson } from './http-client.js'

const games = {
  wuthering_waves: ['wuwa', 'kuro'],
  nte: ['nte', 'tajiduo'],
  endfield: ['endfield', 'hypergryph'],
}

// Pin the path to the role at mount, including the passport on combined Endfield pages.
// A later selection must never receive a pending edit from the old component.
export function drawPlanClient(game) {
  const [local, provider] = games[game]
  const cloud = isCloudMode()
  function resolve() {
    if (cloud !== isCloudMode()) throw new Error('服务模式已变化，请重新打开抽卡页')
    if (!cloud) return { path: '/api/' + local + '/draw-plan' }
    const scope = getAccountScope()
    const target = scope?.sources ? scope.sources[provider] : scope
    if (!target?.role_id || !target.account_id || target.provider !== provider) {
      throw new Error('当前角色不可用，请重新选择游戏账号')
    }
    const { account_id, role_id, user_id, grant_id, version } = target
    const path = '/api/accounts/' + encodeURIComponent(account_id) + '/roles/' + encodeURIComponent(role_id) + '/draw-plan'
    return { path, user_id, grant_id, version }
  }
  const owner = resolve()
  function checkOwner() {
    if (JSON.stringify(resolve()) !== JSON.stringify(owner)) throw new Error('账号已变化，请重新打开抽卡页')
  }
  async function run(options) {
    checkOwner()
    const data = await requestJson(owner.path, { timeoutMs: 15000, ...options })
    if (!data?.revision || !Object.hasOwn(data, 'plan')) throw new Error('规划数据响应异常')
    return data
  }
  function reminder(suffix, options = {}) {
    checkOwner()
    if (!cloud) throw new Error('站内提醒仅在云端提供')
    const base = owner.path.slice(0, -'/draw-plan'.length)
    return requestJson(base + '/reminders' + suffix, { timeoutMs: 15000, ...options })
  }
  return {
    reminders: cloud ? {
      rule: () => reminder(''),
      inbox: () => reminder('/inbox'),
      qqRule: () => reminder('/qq-draw'),
      saveQq: ({enabled, hours, quiet_start, quiet_end}) =>
        reminder('/qq-draw', {method:'PUT', body:{enabled, hours, quiet_start, quiet_end}}),
      save: hours => reminder('', { method:'PUT', body:{ draw_deadline_hours:hours } }),
    } : null,
    load: () => run({}),
    save: (revision, plan) => run({ method: 'PUT', body: { revision, plan } }),
    async analyze(revision, plan, pool, pulls, simulate = false) {
      checkOwner()
      const data = await requestJson(owner.path, {
        method:'POST', timeoutMs:15000, body:{revision,plan,pool,pulls,simulate},
      })
      checkOwner()
      if (!data?.selected || !Array.isArray(data.targets)) throw new Error('试算数据响应异常')
      return data
    },
  }
}
