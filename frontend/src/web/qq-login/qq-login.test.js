import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, text, until } from '../test-utils/app.js'
import { createFakeCloud } from '../test-utils/fake-cloud.js'
import { parseRoute } from '../app/router.js'

const later = () => new Promise(resolve => setTimeout(resolve, 40))
const type = (id, value) => { const field = document.getElementById(id); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })) }
const submit = id => document.getElementById(id).closest('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
const heading = () => text(document.querySelector('h1') || document.createElement('p'))
/** The cloud, with what each step of the link was sent. */
function linkCloud(options) {
  const cloud = createFakeCloud(options), sent = [], handle = cloud.handle
  cloud.handle = (method, path, body) => { if (/\/qq\/login\//.test(path)) sent.push([path.split('/').at(-1), body]); return handle(method, path, body) }
  return { cloud, sent }
}
const refuse = (status, error_code, detail = '不能继续') => ({ status, body: { detail, error_code } })
/** Nothing outside of request bodies may carry the ticket. */
function assertSecret(cloud, ticket) {
  assert.equal(cloud.requests.some(request => request.includes(ticket)), false, 'the ticket is in a request address')
  assert.equal(document.title.includes(ticket), false)
  assert.equal(JSON.stringify([{ ...localStorage }, { ...sessionStorage }]).includes(ticket), false)
}

test('the address of a link is read, and a damaged one has no ticket', () => {
  assert.deepEqual([parseRoute('#/qq-login/Ab-9_x').page, parseRoute('#/qq-login/Ab-9_x').ticket], ['qq-login', 'Ab-9_x'])
  for (const hash of ['#/qq-login', '#/qq-login/', '#/qq-login/a%20b']) assert.equal(parseRoute(hash).ticket, '', hash)
})

test('异环 is logged in to through the link, without reading the site or keeping the ticket', async t => {
  const said = []
  for (const name of ['log', 'info', 'warn', 'error']) t.mock.method(console, name, (...values) => said.push(values.join(' ')))
  const { cloud, sent } = linkCloud()
  await openApp(t, { cloud, hash: '#/qq-login/ticket-nte' })
  await until(() => heading() === '登录异环')
  assert.match(text(), /不是你自己要的，不要填手机号，否则你的资料会登录到别人名下/)
  assert.match(text(), /链接 9:\d\d 内有效，只能登录异环/)
  assert.equal(document.title, '登录游戏 · 游戏管家')
  type('login-mobile', '13800138000'); await later(); submit('login-mobile')
  ;(await until(() => button('发送短信'))).click()
  await until(() => /短信已发送/.test(text()))
  assert.equal(document.getElementById('login-code').autocomplete, 'one-time-code')
  assert.equal(location.hash, '#/qq-login/ticket-nte', 'a reload in the middle still finds the link')
  type('login-code', '123456'); await later(); submit('login-code')
  await until(() => heading() === '已登录异环')
  assert.match(text(), /示例漂泊者.*已经给你建好账号，并绑定了这个 QQ.*发 我的/)
  assert.equal(location.hash, '#/')
  assert.equal(document.activeElement, document.querySelector('h1'))
  const common = { ticket: 'ticket-nte', session_id: 'link-1', mobile: '13800138000' }
  assert.deepEqual(sent, [['open', { ticket: 'ticket-nte' }], ['sessions', { ticket: 'ticket-nte' }], ['sms', common], ['login', { ...common, code: '123456' }]])
  assert.deepEqual(cloud.requests.filter(request => !request.includes('/qq/login/')), ['GET /api/identity/csrf', 'GET /api/identity/csrf'], 'a new token for the login, and nothing of the site')
  assert.equal(cloud.requests[cloud.requests.indexOf('POST /api/qq/login/sessions') - 1], 'GET /api/identity/csrf')
  assertSecret(cloud, 'ticket-nte')
  assert.doesNotMatch(said.join('\n'), /ticket-nte/)
  // Someone who is signed in to the site goes on to it from here.
  button('打开游戏管家网站').click()
  await until(() => /时刻表/.test(text()))
})

test('鸣潮 sends the passed check with the message', async t => {
  let pass
  window.initGeetest4 = (options, ready) => {
    let proof = null
    ready({ onReady: run => { pass = () => { proof = { lot_number: 'l', captcha_output: 'o', pass_token: 'p', gen_time: 'g' }; run(); passed() } }, onSuccess: run => { passed = run }, onError: () => {}, onFail: () => {}, getValidate: () => proof, reset: () => {}, destroy: () => {}, appendTo: element => assert.ok(element.isConnected) })
  }
  let passed
  t.after(() => { delete window.initGeetest4 })
  const { cloud, sent } = linkCloud()
  await openApp(t, { cloud, hash: '#/qq-login/ticket-wuwa' })
  await until(() => heading() === '登录鸣潮')
  type('login-mobile', '13800138000'); await later(); submit('login-mobile')
  await until(() => pass)
  await until(() => button('发送短信')?.disabled)
  pass(); await later()
  button('发送短信').click()
  await until(() => sent.at(-1)[0] === 'sms')
  assert.equal(sent.at(-1)[1].captcha.captcha_id, 'captcha-sample')
})

for (const [name, answer, title, advice] of [
  ['unknown', refuse(404, 'ticket_unknown'), '链接无效', /重新发 登录 鸣潮 或 登录 异环/],
  ['expired', refuse(410, 'ticket_expired'), '链接已过期', /重新发 登录 鸣潮 或 登录 异环/],
  ['taken', refuse(409, 'ticket_taken'), '链接已在另一个浏览器打开', /回到那个浏览器继续/],
  ['switched off', refuse(404, '', 'route_not_available'), '这个网站没有开启 QQ 登录', /打开游戏管家网站/],
  ['already used here', { game: 'wuthering_waves', expires_in: 100, done: { name: '示例漂泊者', new: false } }, '已登录鸣潮', /示例漂泊者.*发 我的/],
]) test(`a link that is ${name} says what to do next and leaves the address`, async t => {
  const { cloud } = linkCloud({ user: null })
  cloud.routes['POST /api/qq/login/open'] = () => answer
  await openApp(t, { cloud, hash: '#/qq-login/ticket-wuwa' })
  await until(() => heading() === title)
  assert.match(text(), advice)
  assert.doesNotMatch(text(), /建好账号/)
  assert.equal(document.getElementById('login-mobile'), null)
  assert.equal(location.hash, '#/')
  assertSecret(cloud, 'ticket-wuwa')
})

test('without a network the link stays, and another try opens it', async t => {
  const { cloud } = linkCloud(), respond = cloud.respond
  cloud.respond = async () => { throw new TypeError('Failed to fetch') }
  await openApp(t, { cloud, hash: '#/qq-login/ticket-nte' })
  await until(() => heading() === '链接没有打开')
  assert.match(text(), /请检查网络/)
  assert.equal(location.hash, '#/qq-login/ticket-nte')
  cloud.respond = respond
  button('重试').click()
  await until(() => heading() === '登录异环')
})

test('a link that ends during the login takes the form away; an ended session does not', async t => {
  const { cloud } = linkCloud()
  cloud.routes['POST /api/qq/login/sms'] = () => refuse(410, 'session_expired', '登录会话已过期')
  await openApp(t, { cloud, hash: '#/qq-login/ticket-nte' })
  await until(() => heading() === '登录异环')
  type('login-mobile', '13800138000'); await later(); submit('login-mobile')
  ;(await until(() => button('发送短信'))).click()
  await until(() => button('重新开始'))
  assert.equal(heading(), '登录异环')
  cloud.routes['POST /api/qq/login/sessions'] = () => refuse(409, 'ticket_taken')
  submit('login-mobile')
  await until(() => heading() === '链接已在另一个浏览器打开')
  assert.equal(document.getElementById('login-mobile'), null)
  assert.match(text(), /重新发 登录 异环/)
})

test('a link whose time runs out while nobody types is over', async t => {
  const { cloud } = linkCloud()
  cloud.routes['POST /api/qq/login/open'] = () => ({ game: 'nte', expires_in: 1, done: null })
  await openApp(t, { cloud, hash: '#/qq-login/ticket-nte' })
  await until(() => heading() === '链接已过期')
  assert.equal(location.hash, '#/')
})

test('a link opened in a tab that shows the site hides it, and another link starts over', async t => {
  const { cloud } = linkCloud(), { visit } = await openApp(t, { cloud })
  await until(() => /时刻表/.test(text()))
  await later()
  const before = cloud.requests.length
  visit('#/qq-login/ticket-nte')
  await until(() => heading() === '登录异环')
  assert.equal(document.querySelector('[data-slot=side-bar]'), null)
  visit('#/qq-login/ticket-wuwa')
  await until(() => heading() === '登录鸣潮')
  assert.deepEqual(cloud.requests.slice(before).filter(request => !/csrf|qq\/login/.test(request)), [])
  visit('#/accounts')
  await until(() => /QQ 机器人/.test(text()))
})
