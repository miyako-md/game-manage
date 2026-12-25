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

/** A game's card on the page, and the sheet with its grants. */
const card = game => document.querySelector(`main section[aria-label=${game}]`)
const sheet = () => document.querySelector('[data-slot=sheet-content]')
const manage = async game => { (await until(() => card(game) && button(`管理登录，${game}`, card(game)), 'the card of ' + game)).click(); return until(sheet) }

test('grants are revoked only after a question, and an unusable one offers a new login', async t => {
  const cloud = createFakeCloud()
  Object.assign(cloud.accounts.find(row => row.account_id === 'acc-nte'), { state: 'role_unavailable', roles: [] })
  await openApp(t, { cloud, hash: '#/accounts' })
  await until(() => /角色不在授权范围内/.test(text(card('异环') || undefined)))
  assert.doesNotMatch(text(), /900001/, 'the game UID is not shown here')
  assert.equal(button('撤销鸣潮库街区的授权'), undefined, 'nothing on the page itself revokes a grant')
  await manage('鸣潮')
  button('撤销鸣潮库街区的授权').click(); await until(() => question.open); settleQuestion(false); await later()
  assert.deepEqual(asked(cloud, /^DELETE/), [])
  button('关闭', sheet()).click(); await until(() => !sheet())
  button('重新授权', card('异环')).click()
  await until(() => document.getElementById('login-mobile'))
  assert.equal(location.hash, '#/accounts?login=nte')
  assert.match(text(), /登录塔吉多/)
  await manage('鸣潮')
  button('撤销鸣潮库街区的授权').click(); await until(() => question.open); settleQuestion(true)
  await until(() => !cloud.accounts.some(row => row.account_id === 'acc-wuwa'))
  await until(() => !/示例漂泊者/.test(text()))
  assert.match(text(card('鸣潮')), /还没连接账号/)
  await until(() => document.activeElement === button('连接鸣潮', card('鸣潮')), 'the focus to stay on the card')
})

test('unlinking a QQ and ending a session ask first, and keep the focus in their panel', async t => {
  const { cloud } = await openApp(t, { hash: '#/accounts' }), sessions = cloud.sessions.length
  const unlink = await until(() => button('解除群聊 1的绑定'))
  unlink.click(); await until(() => question.open); settleQuestion(false); await later()
  button('查看会话').click()
  const end = await until(() => [...document.querySelectorAll('button')].find(element => /登录的会话$/.test(element.getAttribute('aria-label'))))
  end.click(); await until(() => question.open); settleQuestion(false); await later()
  assert.deepEqual(asked(cloud, /^DELETE/), [])
  unlink.focus(); unlink.click(); await until(() => question.open); settleQuestion(true)
  await until(() => /还没有绑定的 QQ/.test(text()) && /^QQ 机器人/.test(text(document.activeElement)), 'the QQ panel to take the focus')
  end.focus(); end.click(); await until(() => question.open); settleQuestion(true)
  await until(() => cloud.sessions.length === sessions - 1 && /^网站/.test(text(document.activeElement)), 'the site panel to take the focus')
})

test('the sheet changes the default character and leads to another login', async t => {
  const { cloud } = await openApp(t, { hash: '#/accounts' })
  const panel = await manage('鸣潮')
  const trigger = panel.querySelector('[aria-label=鸣潮库街区的默认角色]')
  trigger.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  const option = await until(() => [...document.querySelectorAll('[role=option]')].find(element => /示例小号甲/.test(element.textContent)))
  option.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' }))
  await until(() => cloud.accounts[0].roles.find(role => role.role_id === 'wuwa-2').is_default)
  button('添加另一个鸣潮账号', panel).click()
  await until(() => document.getElementById('login-mobile') && !sheet())
  assert.equal(location.hash, '#/accounts?login=wuthering_waves')
})

test('both grants of Endfield stand on one card', async t => {
  await openApp(t, { hash: '#/accounts' })
  await until(() => /鹰角寻访，抽卡记录.*森空岛档案，理智和干员/.test(text(card('终末地') || undefined)))
  assert.match(text(await manage('终末地')), /官服，提供抽卡记录.*来自鹰角授权“示例管理员”，提供理智和干员/)
})

test('a missing Skland grant is said on the card and connected from its sheet', async t => {
  const cloud = createFakeCloud()
  cloud.accounts = cloud.accounts.filter(row => row.provider !== 'skland')
  await openApp(t, { cloud, hash: '#/accounts' })
  await until(() => /森空岛档案，还没连接/.test(text(card('终末地') || undefined)))
  button('连接森空岛', await manage('终末地')).click()
  await until(() => !sheet())
  await until(() => /森空岛档案/.test(text(document.activeElement)), 'the Skland panel to take the focus')
  assert.ok(button('连接“示例管理员”的森空岛', document.activeElement))
})

test('a Skland role that does not match is explained; a secret typed by hand leaves the page at once', async t => {
  const { cloud, sent } = cloudWithBodies()
  cloud.accounts = cloud.accounts.filter(row => row.provider !== 'skland')
  cloud.routes['POST /api/accounts/auth/skland/passport'] = () => ({ status: 409, body: { error_code: 'skland_role_mismatch' } })
  await openApp(t, { cloud, hash: '#/accounts' })
  ;(await until(() => button('连接“示例管理员”的森空岛'))).click()
  await until(() => /对不上/.test(text()))
  assert.deepEqual(sent, [['skland/passport', { account_id: 'acc-hg', role_id: 'end-1' }]])
  button('填写凭证').click(); await until(() => document.getElementById('skland-cred'))
  type('skland-cred', 'sample-secret'); await later(); submit('skland-cred'); await later()
  assert.equal(document.getElementById('skland-cred').value, '')
  assert.deepEqual(sent.at(-1), ['skland/connect', { cred: 'sample-secret', device_id: '' }])
})

test('the QQ code shows its command and lifetime; ordinary users see no site administration', async t => {
  const { cloud } = await openApp(t, { hash: '#/accounts', cloud: createFakeCloud({ user: { user_id: 'user-9', is_admin: false } }) })
  ;(await until(() => button('生成绑定码'))).click()
  await until(() => /绑定 7K4M9Q/.test(text()))
  assert.match(text(), /2 分钟内有效，只能用一次/)
  assert.doesNotMatch(text(), /站点管理|系统更新/)
  assert.deepEqual(asked(cloud, /admin|system/), [])
})

test('the update of the site is asked about only once its window is open', async t => {
  const { cloud } = await openApp(t, { hash: '#/accounts' })
  const open = await until(() => button('检查更新')), system = () => asked(cloud, /system/)
  await until(() => /站点管理/.test(text()))
  assert.deepEqual(system(), [])
  open.click(); await until(() => system().length)
  assert.deepEqual(system(), ['GET /api/system/update'])
})

test('the administrator sees unknown counts as unknown and a cooldown blocks another check', async t => {
  const cloud = createFakeCloud()
  const { cloud: same } = await openApp(t, { cloud, hash: '#/accounts' })
  await until(() => /鸣潮角色攻略：已检查 38 \/ 40 名。4 项等你处理/.test(text()))
  button('攻略更新，详情').click()
  await until(() => /鸣潮角色攻略：已检查 38 \/ 40 名最早一次检查/.test(text()))
  button('立即检查').click()
  await until(() => button('正在检查')?.disabled)
  assert.equal(asked(same, /guides\/check/).length, 1)
  assert.match(text(), /等待下次更新/)
})

test('a grant that no longer works keeps its default character, but can still be revoked', async t => {
  const cloud = createFakeCloud()
  cloud.accounts[0].state = 'credential_unavailable'
  await openApp(t, { cloud, hash: '#/accounts' })
  const panel = await manage('鸣潮')
  assert.match(text(panel), /授权凭据不可用/)
  assert.equal(panel.querySelector('[aria-label=鸣潮库街区的默认角色]').disabled, true)
  assert.equal(button('撤销鸣潮库街区的授权', panel).disabled, false)
})

test('the grants stay on the page when the list cannot be read again after connecting', async t => {
  const cloud = createFakeCloud()
  cloud.accounts = cloud.accounts.filter(row => row.provider !== 'skland')
  await openApp(t, { cloud, hash: '#/accounts' })
  const connect = await until(() => button('连接“示例管理员”的森空岛'))
  cloud.routes['GET /api/accounts'] = 503
  connect.click()
  await until(() => /来源暂时不可用，保留已有数据/.test(text()))
  assert.match(text(card('鸣潮')), /示例漂泊者/); assert.match(text(card('终末地')), /示例管理员/)
})
