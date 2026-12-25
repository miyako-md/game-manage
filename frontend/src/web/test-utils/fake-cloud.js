// A cloud backend made of invented data, for tests and for `npm run dev:web -- --mode demo`.
// It answers the same paths with the same envelopes; nothing in it belongs to a real person.
import { accountAnswers } from './fake-accounts.js'

const HOUR = 3600000, DAY = 24 * HOUR
export const beijing = time => new Date(time + 8 * HOUR).toISOString().slice(0, 19) + '+08:00'
const midnight = now => Math.floor((now + 8 * HOUR) / DAY) * DAY - 8 * HOUR

export const CAPABILITIES = {
  kuro: ['account', 'stamina', 'progress', 'exploration', 'calabash', 'roles', 'combat', 'activities', 'resources'],
  tajiduo: ['account', 'stamina', 'roles', 'progress', 'exploration', 'gacha', 'record', 'realestate', 'vehicles', 'teams'],
  hypergryph: ['account', 'gacha'], skland: ['account', 'combat'],
}
const account = (provider, id, roles, extra = {}) => ({
  account_id: id, grant_id: 'grant-' + id, game: { kuro: 'wuthering_waves', tajiduo: 'nte' }[provider] || 'endfield', provider, channel: 'official', server: 'cn',
  is_default: true, version: 1, state: 'active', capabilities: CAPABILITIES[provider], roles, ...extra,
})
export const fakeAccounts = () => [
  account('kuro', 'acc-wuwa', [{ role_id: 'wuwa-1', display_name: '示例漂泊者', is_default: 1 }, { role_id: 'wuwa-2', display_name: '示例小号甲', is_default: 0 }]),
  account('tajiduo', 'acc-nte', [{ role_id: 'nte-1', display_name: '示例鉴定师', is_default: 1 }]),
  account('hypergryph', 'acc-hg', [{ role_id: 'end-1', display_name: '示例管理员', is_default: 1, game_uid: '900001' }]),
  account('skland', 'acc-sk', [{ role_id: 'sk-1', display_name: '示例管理员', is_default: 1, game_uid: '900001' }], { is_default: false, authorization_source: 'passport', parent_account_id: 'acc-hg', parent_role_id: 'end-1' }),
]

/** What the first page reads. Game pages add their own capabilities (see fake-games.js). */
export function fakeSnapshots(now) {
  const reset = midnight(now) + 4 * HOUR > now ? midnight(now) + 4 * HOUR : midnight(now) + 28 * HOUR
  const monday = (() => { let time = reset; while (new Date(time + 8 * HOUR).getUTCDay() !== 1) time += DAY; return time })()
  return {
    'wuwa-1': {
      account: { nickname: '示例漂泊者', level: 80, extra: { role_id: '100000001', server_id: 'cn' } },
      stamina: { current: 152, maximum: 240, expected_full_at: beijing(now + 8.8 * HOUR) },
      progress: [{ name: '活跃度', cur: 60, total: 100, refresh_at: beijing(reset) }, { name: '战歌重奏', cur: 1, total: 3, refresh_at: beijing(monday) }, { name: '先约电台', cur: 42, total: 70, refresh_at: beijing(now + 24 * DAY) }],
    },
    'nte-1': {
      account: { schema_version: 1, nickname: '示例鉴定师', level: 57, role_id: 'nte-1' },
      stamina: { schema_version: 1, current: 240, maximum: 240, expected_full_at: beijing(now - HOUR), daily_activity: 100, weekly_remaining: 2 },
      gacha: { schema_version: 1, total_draws: 412, total_s: 9, luck_title: '示例称号', pools: [{ name: '限定棋盘', details: [{ name: '示例角色乙', pity: 62, obtained_at: beijing(now - 9 * DAY) }, { name: '示例角色丙', pity: 48, obtained_at: beijing(now - 40 * DAY) }] }] },
    },
    'end-1': {
      account: { schema_version: 1, nickname: '示例管理员', role_id: 'end-1' },
      gacha: { schema_version: 1, pools: [], report: { schema_version: 1, total: 320, six_star: 7, known_exact_intervals: 5, average_exact_pulls: 51.4 } },
    },
    'sk-1': {
      account: { schema_version: 1, base: { name: '示例管理员', level: 60 }, stamina: { current: 74, maximum: 200, expected_full_at: beijing(now + 15.1 * HOUR) },
        progress: [{ id: 'daily', name: '每日活跃', cur: 100, total: 100 }, { id: 'weekly', name: '每周任务', cur: 7, total: 10 }] },
    },
  }
}

const rule = (label, extra) => ({ label, hard: 80, cap: 160, base: 0.008, up: 0.5, step: 1, fields: ['pity', 'guaranteed'], note: '合成规则，用来检查界面。', source: 'https://example.invalid/rules', ...extra })
/** A saved plan with one goal that is covered and one that is not. */
export const fakePlan = now => ({ revision: 'r1', rules: { limited: rule('活动角色'), standard: rule('常驻', { up: null, fields: ['pity'] }), weapon: rule('活动武器') }, plan: {
  balances: { currency: 9920, limited: 12, standard: 30, weapon: 0, moon: null }, calibratedAt: now - 5 * HOUR, useMoon: false,
  targets: [{ name: '示例角色', pool: 'limited', pulls: 60, deadline: now + 9 * DAY }, { name: '示例武器', pool: 'weapon', pulls: 40, deadline: now + 20 * HOUR }], income: [{ resource: 'currency', amount: 1600, at: now + 4 * DAY }] } })

const event = (name, category, start, end, extra = {}) => ({ event_key: 'key-' + name, name, category, start_at: start == null ? null : beijing(start), start_precision: 'minute', end_at: end == null ? null : beijing(end), end_precision: 'minute',
  source: 'bilibili', source_name: 'B站官号', source_title: `关于「${name}」的公告`, source_url: 'https://example.invalid/notice/' + encodeURIComponent(name), ...extra })
export function fakePublic(now) {
  const day = (days, hour = 4, minute = 0) => midnight(now) + days * DAY + hour * HOUR + minute * 60000
  const news = (rows) => rows.map(([title, ago, extra], index) => ({ id: `n${index}-${title}`, title, summary: `${title}的摘要。`, body: `${title}\n\n这是合成的正文，用来检查排版。`, url: 'https://example.invalid/news/' + index,
    published_at: beijing(now - ago * HOUR), source: 'bilibili', source_name: 'B站官号', content_status: 'full', images: [], ...extra }))
  return {
    wuthering_waves: {
      events: [
        event('示例角色唤取', '角色活动唤取', day(-12, 10), day(9, 11, 59)), event('示例武器唤取', '武器活动唤取', day(-12, 10), day(9, 11, 59)),
        event('主题签到活动', '签到福利', day(-6, 10), now + 20 * HOUR, { participation: '联觉等级达到 8 级', rewards: '星声 ×300、贝币 ×80000' }),
        event('限时挑战「示例回响」复刻与专属武器同期开放第二阶段', '限时活动', day(-3, 10), day(12, 3, 59), { rewards: '星声 ×500' }),
        event('深境区本期', '挑战', day(-9), day(5, 3, 59)), event('常驻教学活动', '限时活动', day(-90, 10), null, { permanent: true, end_precision: 'permanent' }),
      ],
      news: news([['下一版本前瞻节目预告', 2], ['主题签到活动说明', 26], ['3.8 版本内容说明', 50, { images: ['https://wutheringwaves.kurogames.com/static4.0/assets/main-bg-7d3fbb99.jpg'] }], ['角色活动唤取「今汐」第二期预告', 74], ['已知异常说明与补偿发放', 98],
        ['一条标题特别长、用来检查两行省略的示例公告：关于限时挑战奖励领取时间调整以及后续版本安排的说明', 140], ['示例角色演示', 170, { content_status: 'video' }], ['示例同人创作征集', 200]]), version: '3.8',
    },
    nte: {
      events: [
        event('示例限定棋盘', '限定棋盘', day(-5, 11), day(16, 5, 59)), event('城市巡游双倍掉落', '资源双倍', day(-1, 5), day(3, 4, 59), { participation: '城市等级 20' }),
        event('异象调查周', '限时活动', day(4, 11), day(18, 4, 59)), event('版本登录礼', '签到福利', day(-5, 11), day(21, 23, 59), { end_precision: 'estimated', end_estimated: true, end_basis: '按上一版本的时长推算' }),
      ],
      news: news([['已知问题与修复进度', 9], ['1.6 版本更新说明', 60, { images: ['https://yh.wanmei.com/images/main260326/brand3-1.jpg'] }], ['娜娜莉角色介绍', 90]]), version: '1.6',
    },
    endfield: {
      events: [
        event('特许寻访「示例」', '特许寻访', day(-8, 12), day(6, 11, 59)), event('多期理智补给', '签到福利', day(-2), null, { end_date: beijing(now).slice(0, 10), end_precision: 'day', end_text: '当日结束' }),
        event('危机合约第一周', '挑战', day(2), day(9, 3, 59)), event('开拓者集结', '限时活动', day(-8, 12), null, { end_precision: 'unknown', end_text: '分项公告时间待确认' }),
      ],
      news: news([['版本更新维护说明', 5]]), version: '示例版本',
    },
  }
}

/**
 * `requests` lists what was asked. Tests change `accounts`, `snapshots`, `feeds` or `routes`
 * (`'GET /api/…': (body, url) => value`, a number for a status, or a Promise) to stage a case.
 * `games` adds what one game's pages read: { role, snapshots: { capability: payload }, routes: { 'GET gacha': … }, publicRoutes: { 'GET /api/public/…': … } };
 * a key of `routes` is the path below /api/accounts/<account>/roles/<role>/.
 */
export function createFakeCloud({ now = Date.now(), user = { user_id: 'user-1', is_admin: true }, games = [], ...given } = {}) {
  const cloud = {
    now, user, requests: [], routes: {}, saves: 1, accounts: fakeAccounts(), snapshots: fakeSnapshots(now), feeds: fakePublic(now), overrides: {}, tickets: { 'ticket-wuwa': { game: 'wuthering_waves' }, 'ticket-nte': { game: 'nte' } }, qqMessage: false, credentials: { username: 'demo', password: 'demo-password' },
    sessions: [{ session_id: 's1', created_at: beijing(now - 3 * HOUR), expires_at: beijing(now + 27 * DAY) }, { session_id: 's2', created_at: beijing(now - 52 * HOUR), expires_at: beijing(now + 25 * DAY) }], ...given,
  }
  const answers = accountAnswers(cloud, beijing)
  for (const game of games) { cloud.snapshots[game.role] = { ...cloud.snapshots[game.role], ...game.snapshots }; Object.assign(cloud.routes, game.publicRoutes) }
  const own = (role, key) => games.find(game => game.role === role)?.routes?.[key]
  const envelope = (account_id, role_id, capability) => {
    const payload = cloud.snapshots[role_id]?.[capability]
    const status = { state: payload === undefined ? 'never' : 'ok', refresh_state: 'idle', last_success_at: payload === undefined ? null : beijing(now - 1000), consecutive_failures: 0, error: null, error_kind: null }
    return { account_id, role_id, capability, payload: payload ?? null, fetched_at: payload === undefined ? null : beijing(now - 1000), state: status.state, stale: false, poll_status: status, ...cloud.overrides[`${role_id}:${capability}`] }
  }
  const feed = (game, capability) => ({ game_id: game, capability, payload: cloud.feeds[game]?.[capability] ?? null, state: cloud.feeds[game]?.[capability] ? 'ok' : 'never', stale: false, fetched_at: beijing(now - 600000), primary_source: 'bilibili',
    version: cloud.feeds[game]?.version, poll_status: { state: 'ok', consecutive_failures: 0, source_statuses: { bilibili: { state: 'ok', stale: false } } }, ...cloud.overrides[`${game}:${capability}`] })

  cloud.handle = async (method, path, body) => {
    const url = new URL(path, 'http://fake'), key = `${method} ${url.pathname}`, parts = url.pathname.split('/').slice(2).map(decodeURIComponent)
    cloud.requests.push(`${method} ${path}`)
    const custom = cloud.routes[key] ?? (parts[0] === 'accounts' && parts[2] === 'roles' ? own(parts[3], `${method} ${parts.slice(4).join('/')}`) : undefined)
    if (custom !== undefined) {
      const value = await (typeof custom === 'function' ? custom(body, url) : custom)
      return typeof value === 'number' ? { status: value, body: {} } : value?.status && value.body ? value : { status: 200, body: value }
    }
    if (parts[0] === 'identity') {
      if (parts[1] === 'csrf') return { status: 200, body: { csrf_token: 'fake-token' } }
      if (parts[1] === 'login') {
        if (body?.username !== cloud.credentials.username || body.password !== cloud.credentials.password) return { status: 401, body: {} }
        cloud.user ||= user; return { status: 200, body: cloud.user }
      }
      if (parts[1] === 'logout') { cloud.user = null; return { status: 200, body: { ok: true } } }
    }
    // The link from the group and the sign-in by a message. `qqMessage` is the message having arrived.
    if (key === 'POST /api/identity/qq-login') { cloud.qqMessage = false; return { status: 200, body: { code: 'K7M2QX', expires_in: 300 } } }
    if (key === 'POST /api/identity/qq-login/check') { if (!cloud.qqMessage) return { status: 200, body: { state: 'waiting', expires_in: 290 } }; cloud.user ||= user; return { status: 200, body: { state: 'signed_in', ...cloud.user } } }
    if (parts[0] === 'qq' && parts[1] === 'login') {
      const ticket = Object.hasOwn(cloud.tickets, body?.ticket) && cloud.tickets[body.ticket]
      if (!ticket) return { status: 404, body: { detail: '链接无效', error_code: 'ticket_unknown' } }
      if (parts[2] === 'open') return { status: 200, body: { game: ticket.game, expires_in: 580, done: ticket.done || null } }
      if (parts[2] === 'sessions') return { status: 200, body: { session_id: 'link-1', expires_in: 300, captcha_id: ticket.game === 'nte' ? null : 'captcha-sample' } }
      if (parts[2] === 'sms') return { status: 200, body: { ok: true, retry_after: 60 } }
      if (parts[2] === 'login') { ticket.done = { name: '示例漂泊者', new: true }; return { status: 200, body: { ok: true, game: ticket.game, ...ticket.done } } }
    }
    if (!cloud.user) return { status: 401, body: {} }
    if (key === 'GET /api/identity/me') return { status: 200, body: cloud.user }
    if (key === 'GET /api/identity/sessions') return { status: 200, body: { sessions: cloud.sessions } }
    if (method === 'DELETE' && parts[1] === 'sessions') { cloud.sessions = cloud.sessions.filter(row => row.session_id !== parts[2]); return { status: 200, body: { ok: true } } }
    if (key === 'GET /api/accounts') return { status: 200, body: { accounts: cloud.accounts } }
    if (parts[0] === 'accounts' && parts[2] === 'roles') {
      if (parts[4] === 'snapshot' && method === 'GET') return { status: 200, body: envelope(parts[1], parts[3], parts[5]) }
      if (parts[4] === 'refresh' && method === 'POST') return { status: 202, body: { state: 'queued' } }
      if (parts[4] === 'draw-plan' && method === 'GET') return { status: 200, body: parts[3] === 'wuwa-1' ? cloud.plan ??= fakePlan(now) : { revision: 'r0', plan: null, rules: fakePlan(now).rules } }
      if (parts[4] === 'draw-plan' && method === 'PUT') return { status: 200, body: cloud.plan = { ...fakePlan(now), revision: `r${++cloud.saves}`, plan: body.plan } }
      if (parts[4] === 'draw-plan' && method === 'POST') return { status: 200, body: { selected: { pulls: body.pulls, probability: 0.634, next: 0.004, remaining: 43, targetRemaining: 123 }, joint: 0.41, targets: body.plan.targets.map((goal, index) => ({ index, name: goal.name, pool: goal.pool, current: 40, projected: 50, required: goal.pulls, probability: 0.7 - index * 0.3, uncertain: false, reset: false, calibrated: !!body.plan.pity?.[goal.pool], advice: index ? '资源不足' : '可以抽', targetRemaining: 100 })),
        ...(body.simulate && { simulation: { pulls: body.pulls, hit: true, state: { pity: 12, guaranteed: false }, events: [{ pull: 38, up: true }] } }) } }
      if (parts[4] === 'reminders' && method === 'GET') return { status: 200, body: parts[5] === 'inbox' ? { messages: [{ id: 'm1', title: '卡池即将截止', body: '“示例武器”还有 20 小时截止。', delivered_at: beijing(now - 2 * HOUR) }] } : parts[5] === 'qq-draw' ? { bound: true, enabled: false, hours: 24, quiet_start: '23:00', quiet_end: '08:00' } : { rule: { draw_deadline_hours: 24, quiet_start: '23:00', quiet_end: '08:00' } } }
    }
    if (key === 'GET /api/admin/dashboard-status') return { status: 200, body: { games: Object.fromEntries(Object.keys(cloud.feeds).map(game => [game, { state: 'ok', issues: [], checked_at: beijing(now - 900000) }])),
      queue: { state: 'ok', message: '通知服务在线', checked_at: beijing(now - 60000) }, backup: { state: 'warning', message: '最近一次备份早于 48 小时', recovery: '请检查备份任务', checked_at: beijing(now - 50 * HOUR) } } }
    if (parts[0] === 'public' && parts[1] === 'games') return { status: 200, body: feed(parts[2], parts[3]) }
    return answers(method, parts, body) || { status: 404, body: { detail: 'fake: ' + key } }
  }
  /** Replaces fetch. Answers are real Response objects, so the HTTP client runs unchanged. */
  cloud.respond = async (path, init = {}) => {
    init.signal?.throwIfAborted()
    const { status, body, headers } = await cloud.handle((init.method || 'GET').toUpperCase(), String(path), init.body ? JSON.parse(init.body) : undefined)
    init.signal?.throwIfAborted()
    return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json', ...headers } })
  }
  return cloud
}
