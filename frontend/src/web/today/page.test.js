import '../test-utils/beijing-time.js'
import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, text, until } from '../test-utils/app.js'
import { overviewStorageKey } from '../../overview-planner.js'

const later = () => new Promise(resolve => setTimeout(resolve, 60))
const block = title => [...document.querySelectorAll('main section')].find(section => section.querySelector('h2')?.textContent === title)
const ready = () => until(() => block('时刻表') && /多期理智补给/.test(text(block('时刻表'))) && /60 \/ 100|活跃度/.test(text(block('今天还没做'))), 'the timetable')
const order = () => [...document.querySelectorAll('main h2')].map(title => title.textContent)

test('the page keeps the order of the design, and repeats of the first screen are off until asked for', async t => {
  await openApp(t); await ready()
  assert.deepEqual(order(), ['未来 24 小时', '今天还没做', '快截止的活动', '新公告', '时刻表', '抽卡', '截止分布', '站点运行'])
  button('自定义今日').click()
  const dialog = await until(() => document.querySelector('[role=dialog]'))
  const choice = [...dialog.querySelectorAll('label')].find(label => /体力明细/.test(label.textContent)).querySelector('[role=checkbox]')
  assert.equal(choice.dataset.state, 'unchecked')
  choice.click(); await until(() => block('体力明细'))
  assert.match(text(block('体力明细')), /示例漂泊者，80 级/)
  assert.equal(localStorage.getItem(overviewStorageKey('user-1')), null, 'the stored choices stay as they are')
})

test('what was hidden before stays hidden, and the list of stamina opens again in this browser', async t => {
  await openApp(t, { storage: { [overviewStorageKey('user-1')]: JSON.stringify({ order: ['nte'], hidden: ['news', 'games'], tasks: [] }), 'gm-today-v1:cloud:user-1': '{"stamina":true}' } })
  await ready()
  assert.deepEqual([block('新公告'), !!block('体力明细')], [undefined, true])
  assert.doesNotMatch(text(block('时刻表')), /结晶波片/)
  assert.match(text(document.querySelector('[aria-label=选择首屏显示的游戏]')), /^异环/)
})

test('later groups wait behind their count, and a day without a published hour leads to its row', async t => {
  await openApp(t); await ready()
  const table = () => text(block('时刻表'))
  assert.doesNotMatch(table(), /异象调查周|示例限定棋盘/)
  const week = [...block('时刻表').querySelectorAll('button')].find(element => /^7 天内 \d+ 项$/.test(text(element)))
  week.click(); await until(() => /异象调查周/.test(table()))
  week.click(); await until(() => !/异象调查周/.test(table()))
  button('另有 1 项今天结束，时刻未公布').click()
  await until(() => /多期理智补给/.test(text(document.activeElement)), 'the row to take the focus')
})

test('an event on the line names itself and opens; the start of the games’ day is marked', async t => {
  // A Wednesday keeps the daily reset separate from the weekly reset on Monday.
  t.mock.method(Date, 'now', () => Date.parse('2026-12-23T11:00:00+08:00'))
  await openApp(t); await ready()
  const chip = await until(() => [...block('未来 24 小时').querySelectorAll('button')].find(element => /^鸣潮，\d\d:\d\d主题签到活动截止$/.test(text(element))))
  assert.match(text(block('未来 24 小时')), /4:00 刷新/)
  assert.match(text(block('未来 24 小时')), /已满不再恢复/)
  const stops = [...block('未来 24 小时').querySelectorAll('button')]
  const daily = stops.find(item => /^鸣潮，活跃度重置，.{2} 04:00$/.test(item.getAttribute('aria-label')))
  if (daily) daily.click()
  else {
    // On Sunday the daily and weekly resets share Monday's 04:00 stop.
    const group = stops.find(item => /^鸣潮，这里有 \d+ 项，展开$/.test(item.getAttribute('aria-label')))
    assert.ok(group)
    group.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
    group.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    const reset = await until(() => [...document.querySelectorAll('[role=menuitem]')].find(item => /^活跃度重置，.{2} 04:00$/.test(text(item))))
    reset.click()
  }
  await until(() => /^04:00.*活跃度/.test(text(document.activeElement)), 'the row of the progress to take the focus')
  chip.click()
  assert.match(text(await until(() => document.querySelector('[role=dialog]'))), /主题签到活动.*联觉等级达到 8 级/)
})

test('on Sunday the daily and weekly resets share a stop and both stay accessible', async t => {
  t.mock.method(Date, 'now', () => Date.parse('2026-12-27T11:00:00+08:00'))
  await openApp(t); await ready()
  const trigger = button('鸣潮，这里有 2 项，展开', block('未来 24 小时'))
  assert.ok(trigger)
  trigger.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, button: 0, pointerType: 'mouse' }))
  trigger.dispatchEvent(new MouseEvent('click', { bubbles: true }))
  await until(() => document.querySelector('[role=menuitem]'))
  const choices = [...document.querySelectorAll('[role=menuitem]')]
  assert.deepEqual(choices.map(item => text(item)), ['活跃度重置，明天 04:00', '战歌重奏重置，明天 04:00'])
  choices[1].dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0 }))
  choices[1].click()
  await until(() => /^04:00.*战歌重奏/.test(text(document.activeElement)), 'the weekly row to take the focus')
})

test('a deadline without a published hour gets no countdown on its poster', async t => {
  await openApp(t); await ready()
  const poster = [...block('快截止的活动').querySelectorAll('button')].find(element => /多期理智补给/.test(text(element)))
  assert.match(text(poster), /今天截止，时刻未公布/)
  assert.doesNotMatch(text(poster), /剩 ?\d/)
})

test('notices show three with their source, a fourth on a large screen, and the rest with the filters on demand', async t => {
  await openApp(t); await ready()
  // The fourth card is there for a large screen only; narrower ones read it in the list.
  const news = () => [...block('新公告').querySelectorAll('.max-3xl\\:hidden')].reduce((all, card) => all.replace(text(card), ''), text(block('新公告')))
  assert.equal(block('新公告').querySelectorAll('.max-3xl\\:hidden').length, 1)
  assert.match(news(), /鸣潮，B站官号，.*下一版本前瞻节目预告/)
  assert.doesNotMatch(news(), /主题签到活动说明/)
  button('更多公告').click(); await until(() => /主题签到活动说明/.test(news()))
  assert.ok(document.querySelector('[aria-label=公告的来源]'))
  button('收起', block('新公告')).click(); await later()
  assert.doesNotMatch(news(), /主题签到活动说明/)
})

test('the administrator sees one line, and below it only what needs attention', async t => {
  await openApp(t); await ready()
  const status = await until(() => /每日备份需要处理/.test(text(block('站点运行'))) && block('站点运行'))
  assert.match(text(status), /请检查备份任务/); assert.doesNotMatch(text(status), /通知服务在线/)
  button('全部状态', status).click(); await until(() => /通知服务在线/.test(text(block('站点运行'))))
})
