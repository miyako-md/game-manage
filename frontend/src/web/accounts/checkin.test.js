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

test('calendar uses the platform date including leap day and rejects invalid dates', () => {
  const days = checkinDays([{ day: '2028-02-29', status: 'unavailable' }], '2028-03-29')
  assert.equal(days[0].date, '2028-02-29')
  assert.equal(days[0].label, '暂不可用')
  assert.throws(() => checkinDays([], '2027-02-29'))
})

async function settingsPage(t, override, cloud = createFakeCloud()) {
  const handle = cloud.handle, writes = []
  cloud.handle = async (method, path, body) => {
    if (method === 'POST' && path.startsWith('/api/checkin/')) writes.push(body)
    return override(method, path, body, () => handle(method, path, body))
  }
  await openApp(t, { cloud, hash: '#/accounts' })
  ;(await until(() => button('签到设置'))).click()
  await until(() => input('异环游戏签到'))
  return writes
}

test('QQ changes during automatic and manual confirmation require a fresh review without replay', async t => {
  const cloud = createFakeCloud(), otherClient = cloud.handle
  const writes = await settingsPage(t, (_, path, body, next) => next(), cloud)
  input('异环游戏签到').click()
  await until(() => input('异环游戏签到').checked)
  button('开启自动签到').click()
  await until(() => question.open)
  assert.doesNotMatch(text(document.querySelector('[role=alertdialog]')), /异环社区/)
  const update = await otherClient('POST', '/api/checkin/settings', { games: { nte: { community: true } }, if_revision: 'r2' })
  assert.equal(update.status, 200)
  settleQuestion(true)
  await until(() => text().includes('签到范围已变'))
  assert.deepEqual(writes[1], { enabled: true, confirm: true, if_revision: 'r2' })
  assert.ok(button('开启自动签到').disabled && button('立即签到').disabled)
  assert.equal(input('异环社区签到').checked, false)
  button('刷新签到设置').click()
  await until(() => input('异环社区签到')?.checked)
  assert.equal(writes.length, 2)
  button('开启自动签到').click()
  await until(() => question.open)
  assert.match(text(document.querySelector('[role=alertdialog]')), /异环游戏、异环社区/)
  settleQuestion(true)
  await until(() => button('暂停自动签到'))
  assert.deepEqual(writes[2], { enabled: true, confirm: true, if_revision: 'r3' })

  button('立即签到').click()
  await until(() => question.open)
  const exclude = await otherClient('POST', '/api/checkin/settings', { excluded_accounts: ['acc-nte'], if_revision: 'r4' })
  assert.equal(exclude.status, 200)
  settleQuestion(true)
  await until(() => text().includes('签到范围已变'))
  assert.deepEqual(writes[3], { if_revision: 'r4' })
  assert.doesNotMatch(text(), /未收到完整回执|示例奖励/)
  button('刷新签到设置').click()
  await until(() => input('排除账号 异环 1')?.checked)
  assert.equal(writes.length, 4)
  button('立即签到').click()
  await until(() => question.open)
  assert.doesNotMatch(text(document.querySelector('[role=alertdialog]')), /异环/)
  settleQuestion(true)
  await until(() => text().includes('示例奖励'))
  assert.deepEqual(writes.slice(4), [{ if_revision: 'r5' }])
})

test('missing or empty revisions keep the displayed preferences read-only until refresh', async t => {
  let first = true
  const writes = await settingsPage(t, async (method, path, body, next) => {
    const response = await next()
    if (path === '/api/checkin/settings') {
      if (first) delete response.body.revision
      if (method === 'POST') response.body.revision = '  '
      first = false
    }
    return response
  })
  assert.ok(button('立即签到').disabled && button('开启自动签到').disabled)
  assert.ok(input('异环游戏签到').disabled && input('排除账号 异环 1').disabled)
  assert.equal(writes.length, 0)
  button('刷新签到设置').click()
  await until(() => input('异环游戏签到') && !input('异环游戏签到').disabled)
  input('异环游戏签到').click()
  await until(() => input('异环游戏签到').checked)
  assert.ok(button('立即签到').disabled && button('开启自动签到').disabled)
  assert.equal(writes.length, 1)
})

test('first consent only includes scheduled projects and Kuro community stays read-only', async t => {
  const writes = await settingsPage(t, async (_, path, body, next) => {
    const response = await next()
    if (path === '/api/checkin/settings') {
      response.body.capabilities.wuthering_waves = { community: { writable: true, refresh_minute: 0 } }
      response.body.capabilities.endfield.game = { writable: true, refresh_minute: null }
    }
    return response
  })
  assert.ok(input('鸣潮社区签到').disabled)
  assert.ok(document.querySelector('a[href="https://www.kurobbs.com/"]'))
  button('开启自动签到').click()
  await until(() => question.open)
  const scope = text(document.querySelector('[role=alertdialog]'))
  assert.match(scope, /异环游戏、异环社区/)
  assert.doesNotMatch(scope, /鸣潮|终末地/)
  settleQuestion(true)
  await until(() => button('暂停自动签到'))
  assert.deepEqual(writes, [{ if_revision: 'r1', enabled: true, confirm: true, games: { nte: { game: true, community: true } } }])
})

test('adding a new project while active needs consent and unlink reloads server settings', async t => {
  let linked = true
  const writes = await settingsPage(t, async (method, path, body, next) => {
    if (method === 'DELETE' && path.includes('/qq/links/')) linked = false
    const response = await next()
    if (!linked && path === '/api/checkin/settings') response.body.enabled = false
    return response
  })
  input('异环游戏签到').click()
  await until(() => input('异环游戏签到').checked)
  assert.deepEqual(writes[0], { if_revision: 'r1', games: { nte: { game: true } } })
  button('开启自动签到').click()
  await until(() => question.open); settleQuestion(true)
  await until(() => button('暂停自动签到'))
  input('异环社区签到').click()
  await until(() => question.open); settleQuestion(false)
  await until(() => !input('异环社区签到').disabled)
  assert.equal(input('异环社区签到').checked, false)
  assert.equal(writes.length, 2)
  input('异环社区签到').click()
  await until(() => question.open); settleQuestion(true)
  await until(() => input('异环社区签到').checked)
  assert.deepEqual(writes[2], { if_revision: 'r3', games: { nte: { community: true } }, confirm: true })
  button('解除群聊 1的绑定').click()
  await until(() => question.open); settleQuestion(true)
  await until(() => button('恢复自动签到'))
  assert.equal(input('异环社区签到').checked, true)
  assert.equal(writes.length, 3)
})

test('failed saves and lost receipts use safe feedback without replay, history can be retried', async t => {
  let failHistory = true
  const writes = await settingsPage(t, (method, path, body, next) => {
    if (method === 'POST' && path === '/api/checkin/settings') return { status: 503, body: { detail: '模拟上游原文' } }
    if (path === '/api/checkin/run' || (failHistory && path === '/api/checkin/history?days=30'))
      return { status: 503, body: { detail: '模拟上游原文' } }
    return next()
  })
  input('异环游戏签到').click()
  await until(() => text().includes('未确认设置是否保存'))
  assert.equal(input('异环游戏签到').checked, false)
  button('立即签到').click()
  await until(() => question.open); settleQuestion(true)
  await until(() => text().includes('未收到完整回执'))
  assert.doesNotMatch(text(), /模拟上游原文/)
  button('签到记录').click()
  await until(() => text().includes('暂时无法读取签到记录'))
  failHistory = false
  button('签到记录').click()
  await until(() => text().includes('示例奖励'))
  assert.equal(document.querySelectorAll('[aria-label="签到日历"] button[aria-pressed]').length, 30)
  assert.equal(writes.length, 2)
})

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
  assert.deepEqual(writes.at(-1)[1], { if_revision: 'r1', excluded_roles: ['nte-1'] })
  input('排除账号 异环 1').click()
  await until(() => input('排除角色 示例鉴定师').disabled && !button('立即签到').disabled)
  assert.deepEqual(writes.at(-1)[1], { if_revision: 'r2', excluded_accounts: ['acc-nte'] })
  button('立即签到').click()
  await until(() => question.open); settleQuestion(true)
  await until(() => writes.at(-1)[0] === '/api/checkin/run' && !button('立即签到').disabled)
  assert.deepEqual(writes.at(-1)[1], { if_revision: 'r3' })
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
  assert.deepEqual(writes.slice(-2).map(row => row[1]), [{ enabled: false, if_revision: 'r5' }, { enabled: true, if_revision: 'r6' }])
  assert.equal(input('异环游戏签到').checked, false)
  assert.equal(input('异环社区签到').checked, true)
  assert.equal(input('排除账号 异环 1').checked, true)
})
