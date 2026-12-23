import '../test-utils/beijing-time.js'
import test from 'node:test'
import assert from 'node:assert/strict'
import { button, openApp, text, until } from '../test-utils/app.js'
import { createFakeCloud } from '../test-utils/fake-cloud.js'

const viewKey = 'gm-view:v1:' + JSON.stringify(['user-1', 'calendar']), view = name => ({ [viewKey]: JSON.stringify({ view: name }) })
const page = () => text(document.getElementById('main') || document.body), axis = () => document.querySelector('[aria-label^=活动时间轴]')
const pick = async (tray, name) => { const item = await until(() => [...document.querySelectorAll(`[aria-label=${tray}] button`)].find(element => text(element) === name)); item.click(); await new Promise(resolve => setTimeout(resolve, 30)) }

test('a new reader sees posters, and the chosen view is kept', async t => {
  await openApp(t, { hash: '#/calendar' })
  await until(() => /主题签到活动/.test(page()))
  assert.equal(document.querySelector('[aria-label=看法] [data-state=on]').textContent.trim(), '海报')
  await pick('看法', '时间轴')
  await until(axis)
  assert.equal(JSON.parse(localStorage.getItem(viewKey)).view, 'chart')
  await pick('看法', '列表')
  assert.match(page(), /今天，星期.*多期理智补给.*今天截止/)
})

test('the timeline shows every event of every game, unfolding what it left out', async t => {
  const cloud = createFakeCloud(), row = cloud.feeds.nte.events[0]
  for (let index = 0; index < 12; index++) cloud.feeds.nte.events.push({ ...row, event_key: 'more-' + index, name: `同期活动 ${index}` })
  await openApp(t, { cloud, hash: '#/calendar', storage: view('chart') })
  const lane = await until(() => axis()?.querySelector('section[aria-label=异环]'))
  assert.deepEqual([...axis().querySelectorAll('section')].map(section => section.getAttribute('aria-label')), ['鸣潮', '异环', '终末地'])
  const shown = () => [...lane.querySelectorAll('button[title]')].length, more = [...lane.querySelectorAll('button')].find(element => /^展开其余/.test(text(element)))
  assert.equal(shown() + Number(/\d+/.exec(text(more))[0]), 16)
  assert.equal(more.getAttribute('aria-expanded'), 'false')
  more.click()
  await until(() => shown() === 16)
  assert.match(text(more), /^收起/)
  assert.match(text(lane), /版本登录礼预计剩/)
  assert.match(text(axis()), /开拓者集结截止未公布/)
  ;[...lane.querySelectorAll('button[title]')].find(element => /城市巡游双倍掉落/.test(text(element))).click()
  assert.match(text(await until(() => document.querySelector('[role=dialog]'))), /城市巡游双倍掉落.*还剩.*城市等级 20/)
})

test('the filters narrow the events, say so, and can be cleared', async t => {
  await openApp(t, { hash: '#/calendar', storage: view('list') })
  await until(() => /主题签到活动/.test(page()))
  await pick('按游戏筛选', '异环')
  await until(() => !/主题签到活动/.test(page()))
  assert.equal(location.hash, '#/calendar?game=nte')
  button('只看关注').click()
  await until(() => /没有符合筛选的活动/.test(page()))
  assert.equal(button('筛选1').getAttribute('aria-expanded'), 'false')
  button('清除筛选').click()
  await until(() => /城市巡游双倍掉落/.test(page()))
  assert.equal(button('只看关注').getAttribute('aria-pressed'), 'false')
})
