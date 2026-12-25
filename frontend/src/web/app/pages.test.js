import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, question, settleQuestion, text, until } from '../test-utils/app.js'
import { createFakeCloud } from '../test-utils/fake-cloud.js'
import { calendarEventKey, calendarStorageKey } from '../../calendar-tools.js'
import { overviewStorageKey } from '../../overview-planner.js'
import { parseRoute } from './router.js'

const h1 = () => text(document.querySelector('main h1, #main h1') || document.body)
const asked = (cloud, pattern) => cloud.requests.filter(request => pattern.test(request))
const later = () => new Promise(resolve => setTimeout(resolve, 40))

test('every address of the current site opens; a damaged one opens the first page', () => {
  const page = hash => { const { page, game, section } = parseRoute(hash); return [page, game, section].filter(Boolean).join(':') }
  assert.deepEqual(['', '#/', '#/calendar?game=nte&event=x', '#/calendar?game=lol', '#/accounts', '#/sessions', '#/game/endfield?tab=ship', '#/game/lol', '#/nothing', '#/game/%E0%A4%A'].map(page),
    ['today', 'today', 'calendar:nte', 'calendar', 'accounts', 'accounts:sessions', 'game:endfield', 'today', 'today', 'today'])
})

test('a tab in the address wins over the remembered one; an address without a tab is completed', async t => {
  const { visit } = await openApp(t, { hash: '#/game/wuthering_waves', storage: { ['gm-view:v1:' + JSON.stringify(['user-1', 'wuthering_waves'])]: '"news"' } })
  await until(() => location.hash === '#/game/wuthering_waves?tab=news')
  visit('#/game/wuthering_waves?tab=overview')
  await until(() => location.hash === '#/game/wuthering_waves?tab=profile', 'the alias to be replaced')
  visit('#/game/nte?tab=guides')
  await until(() => /异环/.test(h1())); await later()
  assert.equal(location.hash, '#/game/nte?tab=guides')
  assert.equal(document.querySelector('nav[aria-label="异环的栏目"] [aria-current=page]').textContent, '角色')
})

test('each game keeps its own character, and data of another character never appears', async t => {
  const cloud = createFakeCloud()
  let release
  cloud.routes['GET /api/accounts/acc-wuwa/roles/wuwa-1/snapshot/account'] = () => new Promise(resolve => { release = () => resolve({ account_id: 'acc-wuwa', role_id: 'wuwa-1', state: 'ok', payload: { nickname: '迟到的漂泊者', level: 80 } }) })
  const { visit } = await openApp(t, { cloud, hash: '#/game/wuthering_waves?tab=news' })
  await until(() => release && document.querySelector('[aria-label=切换角色]'))
  const trigger = document.querySelector('[aria-label=切换角色]')
  trigger.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  const option = await until(() => [...document.querySelectorAll('[role=option]')].find(element => /示例小号甲/.test(element.textContent)))
  option.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0, pointerType: 'mouse' }))
  await until(() => /示例小号甲/.test(h1()))
  release(); await later()
  assert.doesNotMatch(text(document.getElementById('main')), /迟到的漂泊者/)
  visit('#/game/nte?tab=news'); await until(() => /异环/.test(h1()))
  visit('#/game/wuthering_waves?tab=news'); await until(() => /鸣潮/.test(h1()))
  assert.match(text(document.querySelector('[aria-label=切换角色]')), /示例小号甲/)
  assert.deepEqual(asked(cloud, /^PUT/), [], 'the default character stays what it was')
})

test('“更新显示” reads caches only; “同步” asks the game', async t => {
  const { cloud } = await openApp(t, { hash: '#/game/nte?tab=news' })
  const sync = await until(() => button('同步'))
  await until(() => !button('更新显示')?.disabled)
  button('更新显示').click(); await later()
  assert.deepEqual(asked(cloud, /^POST/), [])
  sync.click()
  await until(() => asked(cloud, /^POST .*refresh/).length >= 10)
})

test('a to-do another tab saved survives a change made here', async t => {
  const key = overviewStorageKey('user-1'), mine = { id: 'mine', name: '我的待办', daily: true }
  await openApp(t, { storage: { [key]: JSON.stringify({ order: [], hidden: [], tasks: [mine] }) } })
  const box = await until(() => document.querySelector('[aria-label="完成 我的待办"]'))
  const other = { id: 'other', name: '另一个标签页的待办', daily: true }
  localStorage.setItem(key, JSON.stringify({ order: [], hidden: ['news'], tasks: [mine, other] }))
  box.click(); await later()
  const saved = JSON.parse(localStorage.getItem(key))
  assert.deepEqual([saved.tasks.map(task => [task.id, Number.isInteger(task.checked)]), saved.hidden], [[['mine', true], ['other', false]], ['news']])
  await until(() => /另一个标签页的待办/.test(text()))
  button('删除待办 我的待办').click()
  await until(() => question.open); settleQuestion(false); await later()
  assert.equal(JSON.parse(localStorage.getItem(key)).tasks.length, 2, 'declining keeps it')
  button('删除待办 我的待办').click()
  await until(() => question.open); settleQuestion(true)
  await until(() => JSON.parse(localStorage.getItem(key)).tasks.length === 1)
})

test('a calendar link opens its event, closing it cleans the address, and a gone event is explained', async t => {
  const cloud = createFakeCloud(), row = cloud.feeds.nte.events[1], key = calendarEventKey({ ...row, gameId: 'nte' })
  const { visit } = await openApp(t, { cloud, hash: `#/calendar?game=nte&event=${encodeURIComponent(key)}` })
  const sheet = await until(() => document.querySelector('[role=dialog]'))
  assert.match(text(sheet), /城市巡游双倍掉落.*城市等级 20/)
  button('标记完成', sheet).click(); await later()
  assert.deepEqual(JSON.parse(localStorage.getItem(calendarStorageKey('user-1'))), { [key]: { done: true } })
  button('关闭', sheet).click()
  await until(() => !document.querySelector('[role=dialog]'))
  assert.equal(location.hash, '#/calendar?game=nte')
  visit('#/calendar?event=gone')
  await until(() => /链接里的活动已不在当前日历中/.test(text()))
  visit('#/')
  await until(() => /时刻表/.test(text()))
  assert.equal(document.querySelector('[role=dialog]'), null)
})

test('an estimated deadline needs consent before a reminder can be set', async t => {
  const cloud = createFakeCloud(), row = cloud.feeds.nte.events[3], key = calendarEventKey({ ...row, gameId: 'nte' })
  await openApp(t, { cloud, hash: `#/calendar?event=${encodeURIComponent(key)}` })
  const sheet = await until(() => document.querySelector('[role=dialog]'))
  assert.match(text(sheet), /预计截止.*按上一版本的时长推算/)
  const choice = sheet.querySelector('#event-reminder')
  assert.equal(choice.disabled, true)
  sheet.querySelector('[role=checkbox]').click(); await later()
  assert.equal(choice.disabled, false)
})

test('downloading a reminder again accepts the estimate that is shown now', async t => {
  const cloud = createFakeCloud(), row = cloud.feeds.nte.events[3], key = calendarEventKey({ ...row, gameId: 'nte' }), files = []
  t.mock.method(URL, 'createObjectURL', blob => { files.push(blob); return 'blob:sample' }); t.mock.method(URL, 'revokeObjectURL', () => {}); t.mock.method(HTMLAnchorElement.prototype, 'click', () => {})
  await openApp(t, { cloud, hash: `#/calendar?event=${encodeURIComponent(key)}`, storage: { [calendarStorageKey('user-1')]: JSON.stringify({ [key]: { hours: 24, estimateAccepted: '2026-01-01T00:00:00+08:00' } }) } })
  const sheet = await until(() => document.querySelector('[role=dialog]'))
  assert.equal(button('重新下载', sheet), undefined, 'an old consent is not enough')
  sheet.querySelector('[role=checkbox]').click()
  ;(await until(() => button('重新下载', sheet))).click(); await later()
  assert.equal(JSON.parse(localStorage.getItem(calendarStorageKey('user-1')))[key].estimateAccepted, row.end_at)
  assert.match(await files[0].text(), /BEGIN:VALARM/)
})

test('leaving a changed draw plan asks first and keeps the input when declined', async t => {
  const { visit, cloud } = await openApp(t, { hash: '#/game/wuthering_waves?tab=gacha' })
  const known = await until(() => [...document.querySelectorAll('label')].find(label => /我知道这个池的保底进度/.test(label.textContent)))
  known.querySelector('[role=checkbox]').click()
  await until(() => document.getElementById('odds-pity'))
  visit('#/')
  await until(() => question.open)
  assert.match(location.hash, /tab=gacha/)
  settleQuestion(false); await later()
  assert.ok(document.getElementById('odds-pity'))
  visit('#/'); await until(() => question.open); settleQuestion(true)
  await until(() => /时刻表/.test(text()))
  assert.deepEqual(asked(cloud, /^PUT/), [])
})

for (const [stage, moved, address] of [['before', '', '/'], ['after', '/classic.html', '/classic.html']]) {
  test(`the menu leads to the former interface ${stage} it has moved`, async t => {
    if (moved) document.documentElement.dataset.formerPage = moved
    t.after(() => { delete document.documentElement.dataset.formerPage })
    await openApp(t)
    const menu = await until(() => document.querySelector('[data-slot=side-bar] [aria-label=我的]'))
    menu.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' })); menu.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    const item = await until(() => [...document.querySelectorAll('[role=menuitem]')].find(element => text(element) === '回到原界面'))
    assert.equal(item.getAttribute('href'), address)
  })
}

test('signing out with a changed draw plan asks as well', async t => {
  const { cloud } = await openApp(t, { hash: '#/game/wuthering_waves?tab=gacha' })
  const known = await until(() => [...document.querySelectorAll('label')].find(label => /我知道这个池的保底进度/.test(label.textContent)))
  known.querySelector('[role=checkbox]').click()
  await until(() => document.getElementById('odds-pity'))
  const leave = async () => {
    const menu = document.querySelector('[data-slot=side-bar] [aria-label=我的]')
    menu.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' })); menu.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    const item = await until(() => [...document.querySelectorAll('[role=menuitem]')].find(element => text(element) === '退出登录'))
    item.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0 })); item.click()
    await until(() => question.open)
  }
  await leave(); settleQuestion(false); await later()
  assert.ok(document.getElementById('odds-pity'))
  assert.deepEqual(asked(cloud, /logout/), [])
  await leave(); settleQuestion(true)
  await until(() => button('登录'))
})

test('a plan changed elsewhere is not overwritten', async t => {
  const cloud = createFakeCloud()
  await openApp(t, { cloud, hash: '#/game/wuthering_waves?tab=gacha' })
  const known = await until(() => [...document.querySelectorAll('label')].find(label => /我知道这个池的保底进度/.test(label.textContent)))
  known.querySelector('[role=checkbox]').click()
  const save = await until(() => button('保存'))
  cloud.routes['PUT /api/accounts/acc-wuwa/roles/wuwa-1/draw-plan'] = 409
  save.click()
  await until(() => /没有覆盖原来的数据/.test(text()))
  assert.ok(document.getElementById('odds-pity'), 'the input stays')
  button('撤销改动').click()
})

test('without a grant the first page leads to adding one, and a game page offers it', async t => {
  const { visit } = await openApp(t, { cloud: createFakeCloud({ accounts: [], snapshots: {} }) })
  await until(() => /先连接一款游戏/.test(text()))
  visit('#/game/endfield')
  await until(() => /终末地/.test(h1()))
  assert.equal((await until(() => button('添加授权', document.getElementById('main')))).getAttribute('href'), '#/accounts?login=endfield')
  visit('#/calendar')
  await until(() => /示例角色唤取/.test(text()), 'the public calendar')
})
