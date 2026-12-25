import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, question, settleQuestion, text, until } from '../test-utils/app.js'
import { createFakeCloud } from '../test-utils/fake-cloud.js'

// The sign-in page mentions the 时刻表 as well, so wait for something only the site itself has.
const signedIn = () => until(() => button('更新显示'), 'the first page')
const asked = (cloud, pattern) => cloud.requests.filter(request => pattern.test(request))

test('someone who is not signed in sees the sign-in form and no data is asked for', async t => {
  const { cloud } = await openApp(t, { cloud: createFakeCloud({ user: null }) })
  await until(() => button('登录'))
  assert.deepEqual(asked(cloud, /accounts|public/), [])
  const enter = (name, value) => { const field = document.querySelector(`input[name=${name}]`); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })) }
  enter('username', 'demo'); enter('password', 'wrong-password')
  document.querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
  await until(() => /用户名或密码不正确/.test(text()))
  assert.equal(document.querySelector('input[name=password]').value, '')
  cloud.credentials.password = 'right-password'; cloud.user = null
  cloud.routes['POST /api/identity/login'] = () => { cloud.user = { user_id: 'user-1', is_admin: false }; return cloud.user }
  enter('password', 'right-password')
  document.querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
  await signedIn()
  await until(() => /24 小时内/.test(text()))
  assert.doesNotMatch(text(), /站点运行/, 'administrator tools stay hidden')
})

test('an expired game authorization keeps the site session, an expired session ends it', async t => {
  const cloud = createFakeCloud()
  cloud.routes['GET /api/accounts/acc-wuwa/roles/wuwa-1/snapshot/stamina'] = () => ({ status: 401, body: { error_code: 'auth_expired' } })
  await openApp(t, { cloud })
  await signedIn()
  await until(() => /鸣潮同步失败|鸣潮授权已过期/.test(text()))
  assert.ok(button('更新显示'))
  cloud.user = null
  button('更新显示').click()
  await until(() => button('登录'))
  assert.doesNotMatch(text(), /示例漂泊者|时刻表 北京时间/, 'private data is gone')
})

test('signing out clears the page at once; a failed sign-out offers a retry, not the form', async t => {
  const cloud = createFakeCloud(), { page } = await openApp(t, { cloud })
  await signedIn()
  let fail = true
  cloud.routes['POST /api/identity/logout'] = () => { if (fail) return 503; cloud.user = null; return { ok: true } }
  const menu = document.querySelector('[data-slot=side-bar] [aria-label=我的]')
  menu.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' })); menu.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  const item = await until(() => [...document.querySelectorAll('[role=menuitem]')].find(element => text(element) === '退出登录'))
  item.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0 })); item.click()
  await until(() => !/示例漂泊者/.test(text(page)))
  await until(() => /退出登录未完成/.test(text()))
  assert.equal(button('登录'), undefined)
  fail = false
  button('重试退出').click()
  await until(() => button('登录'))
})

test('another user in a second tab replaces everything that belonged to the first', async t => {
  const cloud = createFakeCloud()
  await openApp(t, { cloud })
  await until(() => /示例漂泊者/.test(text()))
  cloud.user = { user_id: 'user-2', is_admin: false }
  cloud.accounts = []; cloud.snapshots = {}
  button('更新显示').click()
  // The minute check asks who is signed in; showing the tab again does the same.
  const real = Date.now
  t.mock.method(Date, 'now', () => real() + 120000)
  document.dispatchEvent(new Event('visibilitychange'))
  await until(() => /先连接一款游戏/.test(text()))
  assert.doesNotMatch(text(), /示例漂泊者|站点运行/)
})

test('a hidden tab does not check, and checks once when it is shown again', async t => {
  const cloud = createFakeCloud(), real = Date.now
  let ahead = 0, hidden = false
  t.mock.method(Date, 'now', () => real() + ahead)
  Object.defineProperty(document, 'hidden', { configurable: true, get: () => hidden })
  t.after(() => { delete document.hidden })
  await openApp(t, { cloud })
  await signedIn()
  const checks = () => asked(cloud, /GET \/api\/identity\/me/).length, before = checks()
  hidden = true; ahead = 90000
  document.dispatchEvent(new Event('visibilitychange'))
  await new Promise(resolve => setTimeout(resolve, 30))
  assert.equal(checks(), before)
  hidden = false
  const tokens = asked(cloud, /csrf/).length
  document.dispatchEvent(new Event('visibilitychange'))
  await until(() => checks() === before + 1)
  assert.equal(asked(cloud, /csrf/).length, tokens, 'a check writes nothing, so it needs no token')
  document.dispatchEvent(new Event('visibilitychange'))
  await new Promise(resolve => setTimeout(resolve, 30))
  assert.equal(checks(), before + 1)
})

test('revoking a session asks first, then checks who is still signed in', async t => {
  const { cloud } = await openApp(t, { hash: '#/sessions' })
  const revoke = await until(() => [...document.querySelectorAll('button')].filter(element => /撤销.*会话/.test(element.getAttribute('aria-label') || element.textContent))[1])
  revoke.click()
  await until(() => question.open)
  assert.deepEqual(asked(cloud, /^DELETE/), [])
  settleQuestion(true)
  await until(() => asked(cloud, /^DELETE/).length === 1)
  await until(() => cloud.requests.at(-1) !== undefined && cloud.requests.slice(cloud.requests.findIndex(request => request.startsWith('DELETE'))).some(request => request === 'GET /api/identity/me'))
})

test('a sign-out the server answers with 401 is one: the form comes back without a retry', async t => {
  const cloud = createFakeCloud()
  await openApp(t, { cloud })
  await signedIn()
  cloud.routes['POST /api/identity/logout'] = () => { cloud.user = null; return 401 }
  const menu = document.querySelector('[data-slot=side-bar] [aria-label=我的]')
  menu.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' })); menu.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  ;(await until(() => [...document.querySelectorAll('[role=menuitem]')].find(element => text(element) === '退出登录'))).click()
  await until(() => button('登录'))
  assert.equal(button('重试退出'), undefined)
})

test('“更新显示” stays busy until the last read, and public news that fail do not condemn the games', async t => {
  const cloud = createFakeCloud()
  await openApp(t, { cloud })
  await until(() => button('更新显示')?.disabled === false && /示例漂泊者/.test(text()))
  let release
  cloud.routes['GET /api/public/games/nte/events'] = () => new Promise(resolve => { release = () => resolve(503) })
  cloud.routes['GET /api/public/games/nte/news'] = 502
  button('更新显示').click()
  const busy = await until(() => release && button('正在读取'))
  await new Promise(resolve => setTimeout(resolve, 60))
  assert.deepEqual([busy.disabled, busy.getAttribute('aria-busy')], [true, 'true'])
  const reads = cloud.requests.length
  busy.disabled = false; busy.click(); await new Promise(resolve => setTimeout(resolve, 30))
  assert.equal(cloud.requests.length, reads, 'a second click reads nothing')
  release()
  await until(() => button('更新显示')?.disabled === false)
  assert.doesNotMatch(text(document.querySelector('[data-slot=side-bar]')), /失败|过期/)
  assert.doesNotMatch(text(), /异环同步失败/)
})

test('the minute check waits for a running sync', async t => {
  const cloud = createFakeCloud(), real = Date.now
  let ahead = 0, release
  t.mock.method(Date, 'now', () => real() + ahead)
  await openApp(t, { cloud, hash: '#/game/endfield?tab=news' })
  await until(() => button('同步') && !button('更新显示')?.disabled)
  cloud.routes['POST /api/accounts/acc-hg/roles/end-1/refresh/account'] = () => new Promise(resolve => { release = () => resolve(503) })
  const checks = () => asked(cloud, /GET \/api\/identity\/me/).length, before = checks()
  button('同步').click(); await until(() => release)
  ahead = 90000; document.dispatchEvent(new Event('visibilitychange'))
  await new Promise(resolve => setTimeout(resolve, 60))
  assert.equal(checks(), before)
  release()
  await until(() => { document.dispatchEvent(new Event('visibilitychange')); return checks() === before + 1 })
})

test('the accounts page starts over with another user, down to a login that was under way', async t => {
  const cloud = createFakeCloud(), real = Date.now
  await openApp(t, { cloud, hash: '#/accounts?login=nte' })
  const field = await until(() => /示例漂泊者/.test(text()) && document.getElementById('login-mobile'))
  field.value = '13800138000'; field.dispatchEvent(new Event('input', { bubbles: true }))
  button('查看会话').click(); await until(() => button('收起'))
  cloud.user = { user_id: 'user-2', is_admin: false }; cloud.snapshots = {}
  cloud.accounts = [{ ...cloud.accounts[1], roles: [{ role_id: 'other', display_name: '另一位用户', is_default: 1 }] }]
  t.mock.method(Date, 'now', () => real() + 120000)
  document.dispatchEvent(new Event('visibilitychange'))
  await until(() => /另一位用户/.test(text()))
  assert.doesNotMatch(text(), /示例漂泊者|站点管理/)
  assert.ok(!field.isConnected)
  assert.notEqual(document.getElementById('login-mobile')?.value, '13800138000')
  assert.ok(button('查看会话'), 'what was opened is closed again')
})

for (const signIn of [false, true]) test(`#/sessions lists the sessions once ${signIn ? 'after signing in on it' : 'when it is opened directly'}`, async t => {
  const cloud = createFakeCloud(signIn ? { user: null } : {})
  cloud.sessions = [{ session_id: 's1', created_at: '2026-10-16T14:02:00Z', expires_at: '2026-10-23T14:02:00Z' }]
  await openApp(t, { cloud, hash: '#/sessions' })
  if (signIn) {
    await until(() => button('登录'))
    for (const [name, value] of [['username', 'demo'], ['password', 'demo-password']]) { const field = document.querySelector(`input[name=${name}]`); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })) }
    cloud.routes['POST /api/identity/login'] = () => cloud.user = { user_id: 'user-1', is_admin: false }
    document.querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
  }
  await until(() => /10\/16 22:02 登录\s*10\/23 22:02 过期/.test(text()), 'the session, in Beijing time')
  assert.equal(asked(cloud, /^GET \/api\/identity\/sessions$/).length, 1)
})
