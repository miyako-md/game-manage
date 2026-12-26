// The answers of the account page's own requests: game logins, bindings and the administrator's jobs.
const PROVIDERS = { kuro: 'wuthering_waves', tajiduo: 'nte', hypergryph: 'endfield' }
const ok = body => ({ status: 200, body })

export function accountAnswers(cloud, beijing) {
  const { now } = cloud, HOUR = 3600000
  const open = { writable: true, refresh_minute: 0 }
  let revision = 1
  const checkin = {
    enabled: false, slot: 'morning', notify: 'errors', excluded_accounts: [], excluded_roles: [],
    games: {}, confirmed: {}, capabilities: { nte: { game: open, community: open }, endfield: { game: open } },
  }
  const today = beijing(now).slice(0, 10)
  const links = [{ link_id: 'l1', identity: { scene: 'group', group_openid: 'GROUP-SAMPLE', sender_openid: 'SENDER-SAMPLE' } }]
  const sources = Object.values(PROVIDERS).map((game_id, index) => ({ game_id, uid: 1000 + index, queue_state: index ? 'idle' : 'cooldown', next_retry: now / 1000 + 900, status: index === 2 ? 'error' : 'ok', article_count: 40 + index, total: 90, pages: 6, failures: index === 2 ? 3 : 0, history_complete: index !== 1, last_success: beijing(now - HOUR), last_attempt: beijing(now - HOUR / 2) }))
  const guides = { job: { state: 'idle', last_run: { started_at: beijing(now - 20 * HOUR), finished_at: beijing(now - 19 * HOUR), outcome: 'partial' }, next_run_at: beijing(now + 4 * HOUR), retry_after: 0 },
    wuthering_waves: { roles_checked: 38, roles_total: 40, checked_at_oldest: beijing(now - 30 * HOUR), extraction_failed: [], failed: [{ character_id: '9', name: '示例角色壬' }],
      pending: [{ character_id: '1', name: '示例角色甲', title: '示例攻略帖', author: '示例作者', published_at: beijing(now - 50 * HOUR), url: '', state: 'not_extracted' }, { character_id: '2', name: '示例角色乙', title: '示例图片攻略', author: '示例作者', published_at: beijing(now - 60 * HOUR), url: '', state: 'extracted_empty' }] },
    nte: { author_checked_at: beijing(now - 20 * HOUR), new_posts: [{ id: 'p1', role: '示例角色丙', title: '示例新帖', published_at: beijing(now - 9 * HOUR), url: '', known_role: true }], posts: [] },
    discovery: { wuwa: { new_posts: [], checked_at: beijing(now - 20 * HOUR) } }, tower: { checked_at: beijing(now - 20 * HOUR), current_period_covered: true } }
  let session = 0
  return (method, parts, body) => {
    const path = `${method} ${parts.join('/')}`
    if ((path === 'POST checkin/settings' || path === 'POST checkin/run') && body?.if_revision !== `r${revision}`) {
      return { status: 400, body: { detail: 'confirmation_required' } }
    }
    if (path === 'POST checkin/settings' || path === 'GET checkin/settings') {
      if (method === 'POST') {
        const { confirm, games, if_revision, ...changes } = body
        for (const [game, choices] of Object.entries(games || {})) checkin.games[game] = { ...checkin.games[game], ...choices }
        if (confirm) checkin.confirmed = structuredClone(checkin.games)
        Object.assign(checkin, changes)
        revision++
      }
      return ok({ ...checkin, revision: `r${revision}`, accounts: cloud.accounts.filter(row => row.state === 'active' && row.provider !== 'hypergryph') })
    }
    if (path === 'GET checkin/history' || path === 'POST checkin/run') {
      const items = cloud.accounts.some(row => row.account_id === 'acc-sk') ? [
        { day: today, game: 'endfield', kind: 'game', account_id: 'acc-sk', role_id: 'sk-1', status: 'signed', rewards: ['示例奖励 × 1'], executed_at: beijing(now) },
      ] : []
      return ok({ today, items })
    }
    if (parts[0] === 'accounts' && parts[1] === 'auth') {
      const [, , provider, action] = parts
      if (action === 'sessions') return ok({ session_id: `login-${++session}`, expires_in: 300, ...(provider === 'kuro' && { captcha_id: 'captcha-sample' }) })
      if (action === 'sms') return ok({ ok: true, retry_after: 60 })
      if (action === 'login') return ok({ ok: true, account: { configured: true, state: 'active' } })
      if (provider === 'skland') return ok({ ok: true })
    }
    if (parts[0] === 'accounts' && parts[2] === 'authorization') { cloud.accounts = cloud.accounts.filter(row => row.account_id !== parts[1]); return ok({ ok: true }) }
    if (parts[0] === 'accounts' && parts[2] === 'default-role') { for (const role of cloud.accounts.find(row => row.account_id === parts[1]).roles) role.is_default = role.role_id === body.role_id ? 1 : 0; return ok({ ok: true }) }
    if (path === 'POST qq/link-codes') return ok({ code: '7K4M9Q', expires_at: beijing(now + 120000) })
    if (path === 'GET qq/link-attempts') return ok({ links })
    if (path === `DELETE qq/links/${parts[2]}`) { links.splice(links.findIndex(row => row.link_id === parts[2]), 1); return ok({ ok: true }) }
    if (path === 'GET admin/bilibili-source/login/status') return ok({ configured: true, nickname: '示例来源账号', state: 'validated' })
    if (path === 'GET admin/bilibili-source/status') return ok({ sources })
    if (path === 'GET admin/guides') return ok(guides)
    if (path === 'POST admin/guides/check') { guides.job = { ...guides.job, state: 'queued', retry_after: 600 }; return ok({ state: 'queued', retry_after: 600 }) }
    if (parts[1] === 'qq' && parts[2] === 'groups') return ok({ settings: { allowed_games: Object.values(PROVIDERS), image_preference: true, requests_per_minute: 20, quiet_start: null, quiet_end: null } })
    if (path === 'GET system/update') return ok({ repository: 'miyako-md/game-manage', branch: 'codex/cloud-qq-public', relation: 'up_to_date', current: { sha: 'a'.repeat(40), frontend_sha: 'a'.repeat(40) }, latest: { sha: 'a'.repeat(40), message: '示例提交', committed_at: beijing(now - 9 * HOUR) }, checked_at: beijing(now - HOUR), worker_available: true, can_apply: false, unavailable_reason: 'up_to_date' })
    if (path === 'GET calendar/subscription') return ok({ path: '/api/calendar.ics?game=all&key=sample' })
  }
}
