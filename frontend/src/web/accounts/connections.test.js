import { button, click, invalidateSession, openPanel, submit, text, turn, type } from '../test-utils/panels.js'
import test from 'node:test'
import assert from 'node:assert/strict'
import { reactive, ref } from 'vue'
import { toast } from 'vue-sonner'

const grant = (id, provider = 'hypergryph', more = {}) => ({ account_id: id, grant_id: 'grant-' + id, version: 1, game: 'endfield', provider, state: 'active', channel: 'official', roles: [{ role_id: 'role-' + id, display_name: '角色' + id, is_default: true }, { role_id: 'other-' + id, display_name: '备选' + id, is_default: false }], ...more })
async function skland(t, answer, accounts = [grant('A'), grant('B')]) {
  const state = reactive({ accounts }), connected = t.mock.method(toast, 'success', () => {})
  let lists = 0
  const panel = await openPanel(t, 'SklandConnect', answer, { workspace: { state, user: ref('owner'), dashboard: { loadAccounts: () => lists++ } } })
  return { ...panel, state, sent: () => panel.asked('POST', '/skland/passport'), done: () => [connected.mock.callCount(), lists] }
}
const options = () => [...document.querySelectorAll('[role=option]')]
async function open(id) { document.getElementById(id).dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' })); await new Promise(resolve => setTimeout(resolve, 30)); return options().map(text) }
async function pick(id, name) {
  await open(id)
  options().find(option => text(option).startsWith(name)).dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' }))
  await new Promise(resolve => setTimeout(resolve, 30))
}
/** Chooses the second character of the second grant, which nothing chooses by itself. */
async function chooseB() { await pick('skland-account', '角色B'); await pick('skland-role', '备选B') }
const CONNECT = '连接“备选B”的森空岛'

test('only the chosen character of the chosen grant is connected, once, and the list is read again', async t => {
  let answer
  const { page, calls, sent, done } = await skland(t, () => new Promise(resolve => { answer = resolve }))
  assert.equal(button('连接森空岛', page).disabled, true); assert.equal(calls.length, 0, 'opening the page connects nothing')
  await chooseB()
  await click(CONNECT, page)
  const busy = button('正在连接', page)
  assert.deepEqual([busy.disabled, document.getElementById('skland-account').disabled], [true, true])
  busy.disabled = false; busy.click(); await turn()
  assert.deepEqual(sent().map(call => [call.body, call.token]), [[{ account_id: 'B', role_id: 'other-B' }, 'token']])
  answer({ ok: true }); await turn()
  assert.deepEqual(done(), [1, 1])
})

test('only the own, working Hypergryph grants are offered', async t => {
  await skland(t, () => ({}), [grant('A'), grant('C'), grant('revoked', 'hypergryph', { state: 'revoked' }), grant('expired', 'hypergryph', { state: 'expired' }), grant('profile', 'skland'), grant('foreign', 'hypergryph', { user_id: 'someone-else' })])
  assert.deepEqual(await open('skland-account'), ['角色A（官服）', '角色C（官服）'])
})

for (const [what, answer, words] of [
  ['a changed grant', { status: 409, body: { error_code: 'authorization_changed', detail: 'SECRET' } }, /来源授权已经变化，请更新显示后重新选择/],
  ['an expired Hypergryph grant', { status: 401, body: { error_code: 'auth_expired', detail: 'SECRET' } }, /游戏授权不可用，请到「账号与授权」重新登录。原有授权没有改动/],
  ['an outage', { status: 503, body: { detail: 'SECRET' } }, /来源暂时不可用，保留已有数据。原有授权没有改动/],
]) test(`${what} is said in own words, and only the reader tries again`, async t => {
  const { page, sent, done } = await skland(t, () => answer)
  await chooseB(); await click(CONNECT, page)
  assert.match(text(page), words); assert.doesNotMatch(text(page), /SECRET/)
  assert.deepEqual([sent().length, ...done()], [1, 0, 0])
  await click(CONNECT, page)
  assert.equal(sent().length, 2)
})

for (const [what, change] of [['the end of the site session', () => invalidateSession()], ['a new version of the grant', state => { state.accounts[1].version = 2 }]])
  test(`${what} cancels a connection under way and drops its late answer`, async t => {
    let answer
    const { page, state, sent, done } = await skland(t, () => new Promise(resolve => { answer = resolve }))
    await chooseB(); await click(CONNECT, page)
    change(state); await turn()
    assert.equal(sent()[0].signal.aborted, true)
    answer({ ok: true }); await turn()
    assert.deepEqual(done(), [0, 0])
    assert.equal(page.querySelector('[role=alert]'), null)
  })

test('credentials typed by hand go to their own address and leave the page', async t => {
  const { page, asked } = await skland(t, () => ({ ok: true }))
  await click('填写凭证', page)
  await type('skland-cred', 'sample-cred'); await type('skland-device', 'sample-device'); await submit('skland-cred')
  assert.deepEqual(asked('POST', '/skland/connect').map(call => [call.body, call.token]), [[{ cred: 'sample-cred', device_id: 'sample-device' }, 'token']])
  assert.deepEqual(['skland-cred', 'skland-device'].map(id => document.getElementById(id).value), ['', ''])
  await type('skland-cred', 'typed-again'); invalidateSession(); await turn()
  assert.equal(document.getElementById('skland-cred').value, '')
})

const qq = (t, code = '7K4M9Q') => openPanel(t, 'QqBinding', (method, path) => path.endsWith('/link-codes') ? { code, expires_at: '2026-10-16T14:02:00.123456Z' } : { links: [{ link_id: 'l1', identity: { scene: 'group', group_openid: 'SAMPLE-GROUP', sender_openid: 'SAMPLE-SENDER' } }] })
const clipboard = (t, value) => { const before = Object.getOwnPropertyDescriptor(navigator, 'clipboard'); Object.defineProperty(navigator, 'clipboard', { configurable: true, value }); t.after(() => before ? Object.defineProperty(navigator, 'clipboard', before) : delete navigator.clipboard) }

test('the whole command is copied, its end is told in Beijing time, and the reader hears who can see the answers', async t => {
  const copied = [], said = t.mock.method(toast, 'success', () => {})
  clipboard(t, { writeText: async words => { copied.push(words) } })
  const { page } = await qq(t)
  assert.match(text(page), /群里查到的昵称、角色和记录，群成员都能看到/); assert.match(text(page), /SAMPLE-GROUP/)
  await click('生成绑定码', page)
  assert.match(text(page), /绑定 7K4M9Q.*2026-10-16 22:02 过期/)
  await click('复制指令', page)
  assert.deepEqual([copied, said.mock.callCount()], [['绑定 7K4M9Q'], 1])
})

test('a command that cannot be copied is said in Chinese, with or without a clipboard', async t => {
  const said = t.mock.method(toast, 'success', () => {}), { page } = await qq(t)
  await click('生成绑定码', page)
  for (const value of [undefined, { writeText: async () => { throw new DOMException('Document is not focused.', 'NotAllowedError') } }]) {
    clipboard(t, value)
    await click('复制指令', page)
    assert.equal(text(page.querySelector('[role=alert]')), '无法自动复制，请手动复制上面的指令。')
  }
  assert.equal(said.mock.callCount(), 0)
})

test('the end of the site session takes the code and the bound accounts off the page', async t => {
  const { page } = await qq(t)
  await click('生成绑定码', page); assert.match(text(page), /7K4M9Q/)
  invalidateSession(); await turn()
  assert.doesNotMatch(text(page), /7K4M9Q|SAMPLE-GROUP/)
})
