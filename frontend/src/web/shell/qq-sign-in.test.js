import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, text, until } from '../test-utils/app.js'
import { createFakeCloud } from '../test-utils/fake-cloud.js'

const later = (time = 40) => new Promise(resolve => setTimeout(resolve, time))
const CHECK = 'POST /api/identity/qq-login/check'
const checks = cloud => cloud.requests.filter(request => request === CHECK).length
/** A visitor's cloud: nobody is signed in until the message has arrived. */
function visitors() { const cloud = createFakeCloud(); cloud.user = null; return cloud }
async function openCode(t, cloud = visitors()) {
  const { page } = await openApp(t, { cloud })
  ;(await until(() => button('用 QQ 登录'))).click()
  await until(() => /登录网站 K7M2QX/.test(text()))
  return { cloud, page }
}
function hide(t, hidden) {
  Object.defineProperty(document, 'hidden', { configurable: true, value: hidden })
  t.after(() => { delete document.hidden })
  document.dispatchEvent(new Event('visibilitychange'))
}

test('the message in the group signs this browser in, with a session token of its own', async t => {
  const { cloud } = await openCode(t)
  assert.match(text(), /在群里 @ 机器人，把这句发出去/)
  assert.match(text(), /5:00 内有效|4:5\d 内有效/)
  assert.match(text(), /先在群里发 登录 鸣潮 或 登录 终末地/)
  const written = []
  Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: async value => { written.push(value) } } })
  t.after(() => { delete navigator.clipboard })
  button('复制').click(); await later()
  assert.deepEqual(written, ['登录网站 K7M2QX'])
  cloud.qqMessage = true
  await until(() => /时刻表/.test(text()))
  const after = cloud.requests.slice(cloud.requests.indexOf(CHECK) + 1)
  assert.deepEqual(after.slice(0, 2), ['GET /api/identity/csrf', 'GET /api/identity/me'], 'what signing in with a password does')
  const count = checks(cloud)
  await later(2300)
  assert.equal(checks(cloud), count, 'no more questions after signing in')
})

test('the question waits while the page is hidden, is asked at once when it is back, and never twice at a time', async t => {
  const { cloud } = await openCode(t)
  hide(t, true)
  await later(2300)
  assert.equal(checks(cloud), 0)
  let release
  cloud.routes[CHECK] = () => new Promise(resolve => { release = () => resolve({ state: 'waiting', expires_in: 200 }) })
  hide(t, false); await until(() => release)
  hide(t, true); hide(t, false); await later(2300)
  assert.equal(checks(cloud), 1)
  release(); await until(() => /3:20 内有效/.test(text()))
  button('用密码登录').click()
  await until(() => document.activeElement?.id === 'sign-in-qq')
  await later(2300)
  assert.equal(checks(cloud), 1, 'no questions after going back')
})

test('an expired code stops the questions and offers another', async t => {
  const cloud = visitors()
  cloud.routes[CHECK] = () => ({ state: 'expired' })
  await openCode(t, cloud)
  await until(() => /登录码已过期/.test(text()))
  assert.doesNotMatch(text(), /K7M2QX/)
  await later(2300)
  assert.equal(checks(cloud), 1)
  button('换一个登录码').click()
  await until(() => /K7M2QX/.test(text()))
})

test('a lost connection is said and asked again', async t => {
  const cloud = visitors()
  cloud.routes[CHECK] = () => 503
  await openCode(t, cloud)
  await until(() => /没连上网站，正在重试/.test(text()))
  delete cloud.routes[CHECK]
  await until(() => /等你在群里发送/.test(text()))
})

test('a site without QQ and too many codes are named', async t => {
  const cloud = visitors()
  cloud.routes['POST /api/identity/qq-login'] = () => ({ status: 429, headers: { 'Retry-After': '600' }, body: { detail: 'rate_limited' } })
  await openApp(t, { cloud })
  ;(await until(() => button('用 QQ 登录'))).click()
  await until(() => /操作太频繁，请等 10 分钟再试/.test(text()))
  cloud.routes['POST /api/identity/qq-login'] = () => 404
  button('重试').click()
  await until(() => /这个网站没有开启 QQ 登录/.test(text()))
  assert.equal(button('重试'), undefined)
  button('用密码登录').click()
  await until(() => document.getElementById('sign-in-password') && button('使用邀请码注册'))
})
