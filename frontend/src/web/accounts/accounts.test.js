import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, question, settleQuestion, text, until } from '../test-utils/app.js'
import { createFakeCloud } from '../test-utils/fake-cloud.js'

const later = () => new Promise(resolve => setTimeout(resolve, 40))
const type = (id, value) => { const field = document.getElementById(id); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })) }
const submit = id => document.getElementById(id).closest('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
const asked = (cloud, pattern) => cloud.requests.filter(request => pattern.test(request))
const cloudWithBodies = () => {
  const cloud = createFakeCloud(), sent = [], handle = cloud.handle
  cloud.handle = (method, path, body) => { if (/accounts\/auth/.test(path)) sent.push([path.split('/auth/')[1], body]); return handle(method, path, body) }
  return { cloud, sent }
}
/** The widget of the security check, driven by the test. */
function geetest(t) {
  const widget = { shown: 0, resets: 0, destroyed: 0, proof: null }
  window.initGeetest4 = (options, ready) => {
    widget.options = options
    ready({ onReady: run => { widget.ready = run }, onSuccess: run => { widget.pass = () => { widget.proof = { lot_number: 'l', captcha_output: 'o', pass_token: 'p', gen_time: 'g' }; run() } }, onError: () => {}, onFail: () => {},
      getValidate: () => widget.proof, reset: () => { widget.resets++; widget.proof = null }, destroy: () => { widget.destroyed++ }, appendTo: element => { assert.ok(element.isConnected); widget.shown++; widget.ready() } })
  }
  t.after(() => { delete window.initGeetest4 })
  return widget
}

test('Endfield logs in by SMS for the chosen channel, without a security check', async t => {
  const { cloud, sent } = cloudWithBodies()
  await openApp(t, { cloud, hash: '#/accounts?login=endfield' })
  await until(() => document.getElementById('login-mobile'))
  button('B 服').click(); await later()
  assert.match(text(), /先在鹰角官网绑定游戏角色/)
  type('login-mobile', '13800138000'); await later(); submit('login-mobile')
  await until(() => button('发送短信'))
  assert.deepEqual(sent, [['hypergryph/sessions', { channel: 'bilibili' }]], 'no message before the reader asks for one')
  button('发送短信').click()
  await until(() => /短信已发送/.test(text()))
  assert.match(text(), /\d+ 秒后重发/)
  type('login-code', '123456'); await later()
  const lists = asked(cloud, /^GET \/api\/accounts$/).length
  submit('login-code')
  await until(() => asked(cloud, /^GET \/api\/accounts$/).length > lists, 'the list to be read again')
  await until(() => !document.getElementById('login-mobile'))
  assert.deepEqual(sent.slice(1), [['hypergryph/sms', { session_id: 'login-1', mobile: '13800138000' }], ['hypergryph/login', { session_id: 'login-1', mobile: '13800138000', code: '123456' }]])
  assert.equal(location.hash, '#/accounts')
})

test('Wuwa needs a passed check for every message, and a new phone number ends the attempt', async t => {
  const widget = geetest(t), { cloud, sent } = cloudWithBodies()
  cloud.routes['POST /api/accounts/auth/kuro/sms'] = () => ({ status: 503, body: { detail: '短信服务暂时不可用' } })
  await openApp(t, { cloud, hash: '#/accounts?login=wuthering_waves' })
  await until(() => document.getElementById('login-mobile'))
  type('login-mobile', '13800138000'); await later(); submit('login-mobile')
  await until(() => widget.shown === 1)
  assert.equal(button('发送短信').disabled, true)
  widget.pass(); await later()
  button('发送短信').click()
  await until(() => /短信服务暂时不可用/.test(text()))
  assert.equal(sent.at(-1)[1].captcha.captcha_id, 'captcha-sample')
  assert.deepEqual([widget.resets, button('发送短信').disabled], [1, true], 'a used proof is not sent twice')
  type('login-mobile', '13900139000'); await later()
  assert.deepEqual([widget.destroyed, document.getElementById('login-code')], [1, null])
})

test('an answer to an attempt that was given up is dropped', async t => {
  const cloud = createFakeCloud()
  let release
  cloud.routes['POST /api/accounts/auth/tajiduo/sessions'] = () => new Promise(resolve => { release = () => resolve({ session_id: 'late', expires_in: 300 }) })
  await openApp(t, { cloud, hash: '#/accounts?login=nte' })
  await until(() => document.getElementById('login-mobile'))
  type('login-mobile', '13800138000'); await later(); submit('login-mobile')
  await until(() => release)
  type('login-mobile', '13900139000'); await later()
  release(); await later()
  assert.equal(document.getElementById('login-code'), null)
})

test('a session past its time blocks the login and can be started again', async t => {
  const { cloud, sent } = cloudWithBodies()
  cloud.routes['POST /api/accounts/auth/tajiduo/sessions'] = () => ({ session_id: 'short', expires_in: 1 })
  await openApp(t, { cloud, hash: '#/accounts?login=nte' })
  await until(() => document.getElementById('login-mobile'))
  type('login-mobile', '13800138000'); await later(); submit('login-mobile')
  await until(() => document.getElementById('login-code'))
  await until(() => /这次登录已过期/.test(text()))
  assert.equal(document.getElementById('login-code'), null)
  assert.equal(button('重新开始').disabled, false)
  assert.deepEqual(sent, [['tajiduo/sessions', undefined]])
})

test('grants are revoked only after a question, and an unusable one offers a new login', async t => {
  const cloud = createFakeCloud()
  Object.assign(cloud.accounts.find(row => row.account_id === 'acc-nte'), { state: 'role_unavailable', roles: [] })
  await openApp(t, { cloud, hash: '#/accounts' })
  await until(() => /角色不在授权范围内/.test(text()))
  assert.doesNotMatch(text(), /900001/, 'the game UID is not shown here')
  button('撤销').click(); await until(() => question.open); settleQuestion(false); await later()
  assert.deepEqual(asked(cloud, /^DELETE/), [])
  button('重新授权').click()
  await until(() => document.getElementById('login-mobile'))
  assert.equal(location.hash, '#/accounts?login=nte')
  assert.match(text(), /登录塔吉多/)
  button('撤销').click(); await until(() => question.open); settleQuestion(true)
  await until(() => !cloud.accounts.some(row => row.account_id === 'acc-wuwa'))
  await until(() => !/示例漂泊者/.test(text()))
})

test('a Skland role that does not match is explained; a secret typed by hand leaves the page at once', async t => {
  const { cloud, sent } = cloudWithBodies()
  cloud.accounts = cloud.accounts.filter(row => row.provider !== 'skland')
  cloud.routes['POST /api/accounts/auth/skland/passport'] = () => ({ status: 409, body: { error_code: 'skland_role_mismatch' } })
  await openApp(t, { cloud, hash: '#/accounts' })
  ;(await until(() => button('连接“示例管理员”的森空岛'))).click()
  await until(() => /对不上/.test(text()))
  assert.deepEqual(sent, [['skland/passport', { account_id: 'acc-hg', role_id: 'end-1' }]])
  type('skland-cred', 'sample-secret'); await later(); submit('skland-cred'); await later()
  assert.equal(document.getElementById('skland-cred').value, '')
  assert.deepEqual(sent.at(-1), ['skland/connect', { cred: 'sample-secret', device_id: '' }])
})

test('the QQ code shows its command and lifetime; ordinary users see no site administration', async t => {
  const { cloud } = await openApp(t, { hash: '#/accounts', cloud: createFakeCloud({ user: { user_id: 'user-9', is_admin: false } }) })
  ;(await until(() => button('生成绑定码'))).click()
  await until(() => /绑定 7K4M9Q/.test(text()))
  assert.match(text(), /2 分钟内有效，只能用一次/)
  assert.doesNotMatch(text(), /站点管理/)
  assert.deepEqual(asked(cloud, /admin/), [])
})

test('the administrator sees unknown counts as unknown and a cooldown blocks another check', async t => {
  const cloud = createFakeCloud()
  const { cloud: same } = await openApp(t, { cloud, hash: '#/accounts' })
  await until(() => /鸣潮角色攻略：已检查 38 \/ 40 名/.test(text()))
  button('立即检查').click()
  await until(() => button('正在检查')?.disabled)
  assert.equal(asked(same, /guides\/check/).length, 1)
  assert.match(text(), /等待下次更新/)
})
