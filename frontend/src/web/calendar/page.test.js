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

test('the events of each game are read once, from the cache; the filters ask for nothing', async t => {
  const { cloud } = await openApp(t, { hash: '#/calendar?game=nte' }), reads = () => cloud.requests.filter(request => /public|collect/.test(request))
  await until(() => /城市巡游双倍掉落/.test(page()))
  await pick('按游戏筛选', '全部'); await until(() => /主题签到活动/.test(page()))
  await pick('按游戏筛选', '终末地'); await until(() => !/主题签到活动/.test(page()))
  assert.deepEqual(reads(), ['wuthering_waves', 'nte', 'endfield'].map(game => `GET /api/public/games/${game}/events`))
})

test('a game that cannot be read keeps its events, while the others move on', async t => {
  const cloud = createFakeCloud(), rename = round => { for (const game of ['nte', 'endfield']) cloud.feeds[game].events[0].name = `${game}第${round}轮` }
  rename(1)
  await openApp(t, { cloud, hash: '#/calendar', storage: view('list') })
  await until(() => /nte第1轮/.test(page()) && !button('更新显示')?.disabled)
  rename(2); cloud.routes['GET /api/public/games/nte/events'] = 503
  button('更新显示').click(); await until(() => /endfield第2轮/.test(page()) && /异环的活动读取失败正在显示已有活动/.test(page()))
  assert.match(page(), /nte第1轮/)
  await pick('按游戏筛选', '终末地'); await until(() => !/读取失败/.test(page()))
  await pick('按游戏筛选', '异环'); await until(() => /读取失败/.test(page()))
  delete cloud.routes['GET /api/public/games/nte/events']
  await until(() => !button('更新显示')?.disabled)
  button('更新显示').click(); await until(() => /nte第2轮/.test(page()) && !/读取失败/.test(page()))
})

test('events that arrive after another user has taken over are dropped', async t => {
  const cloud = createFakeCloud(), real = Date.now, releases = []
  await openApp(t, { cloud, hash: '#/calendar', storage: view('list') })
  await until(() => /主题签到活动/.test(page()) && !button('更新显示')?.disabled)
  const kept = structuredClone(cloud.feeds.nte.events), late = { state: 'ok', payload: [{ ...kept[0], name: '换用户前的迟到活动' }] }
  cloud.routes['GET /api/public/games/nte/events'] = () => new Promise(resolve => releases.push(() => resolve(late)))
  button('更新显示').click(); await until(() => releases.length)
  delete cloud.routes['GET /api/public/games/nte/events']
  cloud.user = { user_id: 'user-2', is_admin: false }; cloud.accounts = []; cloud.snapshots = {}
  for (const feed of Object.values(cloud.feeds)) feed.events = [{ ...kept[1], name: '新用户看到的活动' }]
  t.mock.method(Date, 'now', () => real() + 120000); document.dispatchEvent(new Event('visibilitychange'))
  await until(() => /新用户看到的活动/.test(page()))
  releases.forEach(release => release()); await new Promise(resolve => setTimeout(resolve, 50))
  assert.doesNotMatch(page(), /迟到活动|主题签到活动/)
})
