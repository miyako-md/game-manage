import test from 'node:test'
import assert from 'node:assert/strict'
import { click, openPanel, submit, text, turn, type } from '../test-utils/panels.js'

const value = id => document.getElementById(id).value

test('signing in asks for the site account only, and nothing of it is stored', async t => {
  localStorage.clear(); sessionStorage.clear()
  let answer, done = 0
  const { page, asked } = await openPanel(t, 'SignIn', () => new Promise(resolve => { answer = resolve }), { props: { onDone: () => done++ } })
  assert.match(text(page), /登录游戏管家/); assert.doesNotMatch(text(page), /手机号|森空岛|鹰角/)
  await type('sign-in-name', ' alice '); await type('sign-in-password', 'sample-password'); await submit('sign-in-password')
  await submit('sign-in-password')
  assert.deepEqual(asked('POST', '/identity/login').map(call => [call.body, call.token]), [[{ username: 'alice', password: 'sample-password' }, 'token']], 'one request, however often the form is sent')
  answer({ user_id: 'A' }); await turn()
  assert.deepEqual([done, value('sign-in-password'), localStorage.length, sessionStorage.length], [1, '', 0, 0])
})

test('a user name against the rules is refused before anything is sent, and the secrets are cleared', async t => {
  const { page, calls } = await openPanel(t, 'SignIn', () => assert.fail('nothing may be sent'))
  await click('使用邀请码注册', page)
  assert.match(text(page), /3–64 位字母、数字、下划线、点或短横线/)
  await type('sign-in-name', '朋友账号'); await type('sign-in-password', 'sample-password'); await type('sign-in-invite', 'sample-invite'); await submit('sign-in-invite')
  assert.match(text(page), /用户名需为 3–64 位英文字母、数字、下划线（_）、点（\.）或短横线（-）/)
  assert.deepEqual([calls.length, value('sign-in-name'), value('sign-in-password'), value('sign-in-invite')], [0, '朋友账号', '', ''])
})

test('changing between signing in and registering forgets the secrets', async t => {
  const { page } = await openPanel(t, 'SignIn', () => 500)
  await click('使用邀请码注册', page)
  await type('sign-in-password', 'sample-password'); await type('sign-in-invite', 'sample-invite')
  await click('已有账号，去登录', page)
  assert.equal(value('sign-in-password'), '')
  await click('使用邀请码注册', page)
  assert.equal(value('sign-in-invite'), '')
})
