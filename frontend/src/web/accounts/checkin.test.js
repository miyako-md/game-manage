import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, question, settleQuestion, text, until } from '../test-utils/app.js'
import { createFakeCloud } from '../test-utils/fake-cloud.js'
import { checkinDays } from './checkin.js'

test('the calendar spans today in Beijing and 29 earlier days, preserving unconfirmed results', () => {
  const days = checkinDays([
    { day: '2026-12-02', status: 'signed' },
    { day: '2026-12-03', status: 'already' },
    { day: '2027-01-01', status: 'signed' },
    { day: '2027-01-01', status: 'unknown' },
    { day: '2027-01-02', status: 'unsigned' },
  ], Date.parse('2026-12-31T16:00:00Z'))
  assert.equal(days.length, 30)
  assert.equal(days[0].date, '2026-12-03')
  assert.equal(days[0].label, '已签')
  assert.equal(days[1].label, '无记录')
  assert.equal(days.at(-1).date, '2027-01-01')
  assert.equal(days.at(-1).label, '待确认')
  assert.equal(days.flatMap(day => day.items).length, 3)
})

const input = label => document.querySelector('input[aria-label="' + label + '"]')

test('manual checks respect exclusions independently of automatic choices, which survive a pause', async t => {
  const cloud = createFakeCloud(), writes = []
  const handle = cloud.handle
  cloud.handle = (method, path, body) => {
    if (method === 'POST' && path.startsWith('/api/checkin/')) writes.push([path, body])
    return handle(method, path, body)
  }
  await openApp(t, { cloud, hash: '#/accounts' })
  ;(await until(() => button('签到设置'))).click()
  await until(() => input('异环游戏签到'))
  assert.equal(input('异环游戏签到').checked, false)
  assert.equal(input('鸣潮社区签到').disabled, true)
  assert.ok(button('开启自动签到'))
  input('排除角色 示例鉴定师').click()
  await until(() => input('排除角色 示例鉴定师').checked && !button('立即签到').disabled)
  assert.deepEqual(writes.at(-1)[1], { excluded_roles: ['nte-1'] })
  input('排除账号 异环 1').click()
  await until(() => input('排除角色 示例鉴定师').disabled && !button('立即签到').disabled)
  assert.deepEqual(writes.at(-1)[1], { excluded_accounts: ['acc-nte'] })
  button('立即签到').click()
  await until(() => question.open); settleQuestion(true)
  await until(() => writes.at(-1)[0] === '/api/checkin/run' && !button('立即签到').disabled)
  assert.deepEqual(writes.at(-1)[1], {})
  assert.ok(button('开启自动签到'))
  input('异环社区签到').click()
  await until(() => !button('开启自动签到').disabled && writes.length === 4)
  button('开启自动签到').click()
  await until(() => question.open)
  assert.match(text(document.querySelector('[role=alertdialog]')), /异环社区/)
  settleQuestion(false)
  await until(() => !question.open && !button('开启自动签到').disabled)
  assert.equal(writes.length, 4)
  button('开启自动签到').click()
  await until(() => question.open); settleQuestion(true)
  ;(await until(() => button('暂停自动签到'))).click()
  assert.equal(writes[4][1].confirm, true)
  ;(await until(() => button('恢复自动签到'))).click()
  await until(() => button('暂停自动签到'))
  assert.deepEqual(writes.slice(-2).map(row => row[1]), [{ enabled: false }, { enabled: true }])
  assert.equal(input('异环游戏签到').checked, false)
  assert.equal(input('异环社区签到').checked, true)
  assert.equal(input('排除账号 异环 1').checked, true)
})
