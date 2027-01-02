import { archiveCovers, archiveIcons } from '../archive-games.js'
import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick, reactive } from 'vue'
import { loadVue, mount, nodes, content } from '../test-utils/vue.js'
import { calendarEventKey, calendarStorageKey } from '../calendar-tools.js'

const Overview = await loadVue(new URL('./OverviewPage.vue', import.meta.url))
const now = Date.parse('2026-10-17T12:00:00+08:00')
const wuwa = { game_id: 'wuthering_waves', display_name: '鸣潮', capabilities: ['stamina', 'roles', 'events'], credentials_configured: true }
const role = (name, level, icon = true) => ({ role_id: name, name, level, icon_url: icon ? `https://web-static.kurobbs.com/r${level}.png` : '' })
const byClass = (root, name) => {
  const walk = n => [...(String(n.props.class ?? '').split(/\s+/).includes(name) ? [n] : []), ...n.children.flatMap(walk)]
  return walk(root)
}

function storage(t) {
  const previous = Object.getOwnPropertyDescriptor(globalThis, 'localStorage'), map = new Map()
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: {
    getItem: key => map.get(key), setItem: (key, value) => map.set(key, value),
  } })
  t.after(() => previous ? Object.defineProperty(globalThis, 'localStorage', previous) : delete globalThis.localStorage)
  return map
}

const archives = [
  { game_id: 'arknights', display_name: '明日方舟', credentials_configured: true, capabilities: ['gacha'] },
  { game_id: 'star_rail', display_name: '崩坏：星穹铁道', credentials_configured: true, capabilities: ['gacha'] },
]

test('a local ledger uses the selected game artwork and reports pull counts without login or pity claims', async t => {
  const gacha = { fetched_at: '2026-10-17T01:00:00Z', payload: {
    schema_version: 1, total: 240, high: 5, profiles: 2,
    latest: '2026-10-13 08:50:00', updated_at: '2026-10-14T03:25:00Z',
  } }
  const root = mount(t, Overview, { games: archives, now, snapshots: { arknights: { gacha }, star_rail: { gacha } } })
  const hero = () => byClass(root, 'ov-hero')[0]
  const [ak, rail] = byClass(root, 'ov-game')
  assert.match(content(ak), /240.*抽.*6★.*5/)
  assert.match(content(rail), /240.*抽.*5★.*5/)
  assert.match(content(rail), /最近更新的账号/)
  assert.doesNotMatch(content(rail), /6★|特许寻访|回满|登录|社区数据/)
  assert.equal(nodes(rail, 'img')[0].props.src, archiveIcons.star_rail)
  assert.deepEqual(nodes(rail, 'a').map(n => n.props.href), ['#/game/star_rail?tab=gacha', '#/game/star_rail?tab=import'])
  assert.ok(nodes(hero(), 'img').some(n => n.props.src === archiveCovers.arknights))
  nodes(hero(), 'button').find(n => content(n) === '崩坏：星穹铁道').props.onClick()
  await nextTick()
  assert.ok(nodes(hero(), 'img').some(n => n.props.src === archiveCovers.star_rail))
  assert.match(content(hero()), /本机账本.*240.*5★/)
  assert.doesNotMatch(content(hero()), /6★|特许寻访|登录/)
})

test('a cover that fails to load is not requested again', async t => {
  const root = mount(t, Overview, { games: [archives[0]], now, snapshots: {} })
  const covers = () => nodes(byClass(root, 'ov-hero')[0], 'img').filter(n => n.props.src === archiveCovers.arknights)
  assert.equal(covers().length, 1)
  covers()[0].props.onError()
  await nextTick()
  assert.equal(covers().length, 0)
})

test('an empty local archive points to import and never invents an update', t => {
  const root = mount(t, Overview, { games: [archives[0]], now,
    snapshots: { arknights: { gacha: { fetched_at: '2026-10-17T01:00:00Z',
      payload: { schema_version: 1, total: 0, high: 0, profiles: 0, latest: null, updated_at: null } } } } })
  const card = byClass(root, 'ov-game')[0]
  assert.match(content(card), /待导入/)
  assert.doesNotMatch(content(card), /登录|更新于|特许寻访|距上次/)
  assert.equal(nodes(byClass(root, 'ov-hero')[0], 'a').some(n => n.props.href === '#/game/arknights?tab=import'), true)
})

test('custom tasks are scoped, checkable, removable and reset across the weekly boundary', async t => {
  storage(t)
  const props = reactive({ games:[wuwa], userScope:'one', now:Date.parse('2026-12-21T03:55:00+08:00') })
  const root = mount(t, Overview, props)
  const click = async label => { nodes(root,'button').find(n => content(n) === label).props.onClick(); await nextTick() }
  await click('＋ 添加待办')
  await click('每周')
  nodes(root,'input').find(n => n.props.type === 'text').props.onInput({target:{value:'看看周常'}})
  await nextTick()
  nodes(root,'form')[0].props.onSubmit({preventDefault(){}})
  await nextTick()
  assert.match(content(root),/看看周常.*每周一/)
  const box = () => nodes(byClass(root,'custom-task')[0],'input')[0]
  box().props.onChange()
  await nextTick()
  assert.equal(box().props.checked,true)
  props.userScope = 'two'
  await nextTick()
  assert.doesNotMatch(content(root),/看看周常/)
  props.userScope = 'one'
  await nextTick()
  assert.equal(box().props.checked,true)
  props.now += 300000
  await nextTick()
  assert.equal(box().props.checked,false)
  await click('删除')
  assert.doesNotMatch(content(root),/看看周常/)
})

test('auth errors pause refill warnings and link to credentials; deadlines carry a unique event key', t => {
  const navigation = []
  const root = mount(t, Overview, { games:[wuwa], userScope:'cloud-user', now,
    onNavigate:(...args)=>navigation.push(args),
    snapshots:{wuthering_waves:{
      account:{poll_status:{state:'auth_expired'}},
      stamina:{payload:{current:99, maximum:100, expected_full_at:'2026-10-17 13:00'}},
      events:{payload:[{name:'阶段奖励',start_at:'2026-10-17 08:00',end_at:'2026-10-17 13:00'}]},
    }},
  })
  assert.match(content(root), /更新显示/)
  assert.doesNotMatch(content(root),/体力已达|预计.*回满/)
  nodes(root,'button').find(n=>content(n)==='重新授权').props.onClick()
  byClass(root,'urgent-event')[0].props.onClick()
  assert.deepEqual(navigation[0],['accounts','wuthering_waves'])
  assert.deepEqual(navigation[1].slice(0,2),['calendar','wuthering_waves'])
  assert.match(navigation[1][2],/阶段奖励/)
})

test('estimated and admin deadlines stay labelled in all overview reminders', t => {
  for (const [precision,label] of [['estimated','预计'],['manual','管理员修正']]) {
    const row = {name:'奖池',start_at:'2026-10-17 08:00',end_at:'2026-10-17 13:00',
      end_estimated:precision==='estimated',end_precision:precision}
    const root = mount(t,Overview,{games:[wuwa],now,snapshots:{wuthering_waves:{events:{payload:[row]}}}})
    for (const cls of ['urgent-event','event-card-end','ov-next']) {
      assert.ok(content(byClass(root,cls)[0]).includes(label),cls)
    }
  }
})

test('completed calendar events stay readable but no longer count toward pending deadlines', t => {
  const data = storage(t)
  const event = {name:'已领取',category:'签到',start_at:'2026-10-17 08:00',end_at:'2026-10-17 13:00'}
  const key = calendarEventKey({...event,gameId:'wuthering_waves'})
  data.set(calendarStorageKey('one'),JSON.stringify({[key]:{done:true}}))
  const props = {games:[wuwa],now,snapshots:{wuthering_waves:{events:{payload:[event]}}}}
  const root = mount(t,Overview,{...props,userScope:'one'})
  assert.match(content(byClass(root,'event-card')[0]),/已完成/)
  assert.equal(byClass(root,'urgent-event').length,0)
  assert.equal(byClass(root,'ov-next').length,0)
  assert.equal(byClass(mount(t,Overview,{...props,userScope:'two'}),'urgent-event').length,1)
})

test('layout order and hidden modules persist on remount', async t => {
  storage(t)
  const props = {games:[wuwa, {game_id:'nte', display_name:'异环', capabilities:[]}], now}
  const root = mount(t,Overview,props)
  nodes(root,'button').find(n=>content(n)==='自定义首页').props.onClick()
  await nextTick()
  nodes(root,'button').find(n=>n.props['aria-label']==='上移异环').props.onClick()
  nodes(root,'input')[0].props.onChange()
  await nextTick()
  const fresh = mount(t,Overview,props)
  assert.equal(byClass(fresh,'ov-hero').length,0)
  assert.match(content(byClass(fresh,'ov-game')[0]),/异环/)
})

test('game cards show the five newest pictured roles in catalogue order and the whole roster count', t => {
  // Real catalogue names: 莉莉 is listed first (newest), 秋水 near the end; level does not decide.
  const roles = [role('今汐', 90), role('莉莉', 10), role('心', 60), role('椿', 70, false), role('秋水', 85), role('长离', 50), role('守岸人', 40)]
  const root = mount(t, Overview, { games: [wuwa], now, snapshots: { wuthering_waves: { roles: { payload: roles } } } })
  const faces = nodes(byClass(root, 'roster-faces')[0], 'img').map(img => img.props.alt)
  assert.deepEqual(faces, ['莉莉', '心', '守岸人', '长离', '今汐'])
  assert.match(content(byClass(root, 'summary-roster')[0]), /7 名角色/)
  const nte = { game_id: 'nte', display_name: '异环', capabilities: ['roles'], credentials_configured: true }
  const entries = [1003, 1076, 1012, 1050, 1001, 1060].map(id => ({ id: String(id), name: `异能者${id}`, level: 2000 - id, icon_url: `https://webstatic.tajiduo.com/r${id}.png` }))
  const nteRoot = mount(t, Overview, { games: [nte], now, snapshots: { nte: { roles: { payload: { entries } } } } })
  assert.deepEqual(nodes(byClass(nteRoot, 'roster-faces')[0], 'img').map(img => img.props.alt), ['异能者1076', '异能者1060', '异能者1050', '异能者1012', '异能者1003'])
  const none = mount(t, Overview, { games: [wuwa], now, snapshots: { wuthering_waves: { roles: { payload: [role('甲', 60, false)] } } } })
  assert.equal(byClass(none, 'summary-roster').length, 0, 'no row without a picture')
})

test('roster pictures retry only the same role avatar and keep the real roster count', async t => {
  const root = mount(t, Overview, { games: [wuwa], now, snapshots: { wuthering_waves: { roles: { payload: [
    { role_id: 'a', name: '角色甲', level: 90, icon_url: 'https://example.com/missing.png', avatar_url: 'https://example.com/avatar.png' },
  ] } } } })
  const picture = () => nodes(byClass(root, 'roster-faces')[0], 'img')[0]
  picture().props.onError(); await nextTick()
  assert.equal(picture().props.src, 'https://example.com/avatar.png')
  assert.match(content(byClass(root, 'summary-roster')[0]), /1 名角色/)
  picture().props.onError(); await nextTick()
  assert.equal(byClass(root, 'summary-roster').length, 0)
})

test('the first deadline leads, and the week chart counts deadlines per Beijing day', t => {
  const events = [
    { name: '明日截止', start_at: '2026-10-10 10:00', end_at: '2026-10-18 03:59', category: '限时活动' },
    { name: '今晚截止', start_at: '2026-10-12 10:00', end_at: '2026-10-17 23:59', category: '限时活动' },
    { name: '下月截止', start_at: '2026-10-12 10:00', end_at: '2026-11-20 03:59' },
  ]
  const root = mount(t, Overview, { games: [wuwa], now, snapshots: { wuthering_waves: { events: { payload: events } } } })
  assert.match(content(byClass(root, 'ov-next')[0]), /最近截止.*今晚截止.*1.*天后结束/)
  const bars = nodes(byClass(root, 'bar-chart')[0], 'li').map(content)
  assert.equal(bars.length, 7)
  assert.match(bars[0], /今天/); assert.match(bars[0], /1 项/)
  assert.match(bars[1], /明天/); assert.match(bars[1], /1 项/)
  assert.ok(bars.slice(2).every(bar => /0 项/.test(bar)), 'events beyond the week are not counted')
  assert.match(content(byClass(root, 'ov-stats')[0]), /3.*进行中的活动.*2.*3 天内截止/)
})

test('deadline range switching preserves the next event and counts all dates without zero-value bars', async t => {
  const events = [
    { name: '最近活动', start_at: '2026-10-10 10:00', end_at: '2026-10-18 03:59' },
    { name: '下月活动', start_at: '2026-10-10 10:00', end_at: '2026-11-05 03:59' },
  ]
  const root = mount(t, Overview, { games: [wuwa], now, snapshots: { wuthering_waves: { events: { payload: events } } } })
  const chart = () => byClass(root, 'bar-chart')[0]
  const next = content(byClass(root, 'ov-next')[0])
  assert.match(content(byClass(root, 'chart-summary')[0]), /1 项 7 天内结束/)
  assert.equal(byClass(chart(), 'bar-fill').length, 1)
  nodes(root, 'button').find(button => content(button) === '30 天').props.onClick()
  await nextTick()
  assert.match(content(byClass(root, 'chart-summary')[0]), /2 项 30 天内结束/)
  assert.equal(byClass(chart(), 'bar-col').length, 30)
  assert.equal(byClass(chart(), 'bar-fill').length, 2)
  assert.equal(content(byClass(root, 'ov-next')[0]), next)
  nodes(root, 'button').find(button => content(button) === '7 天').props.onClick()
  await nextTick()
  assert.equal(byClass(chart(), 'bar-col').length, 7)
  assert.equal(byClass(chart(), 'bar-fill').length, 1)
})

test('daily rows share the rounded gauge and keep empty and done states distinct', t => {
  const root = mount(t, Overview, { games: [wuwa], now, snapshots: { wuthering_waves: { progress: { payload: [
    { name: '活跃度', cur: 50, total: 100 },
    { name: '周常', cur: 0, total: 3, refresh_at: '2026-10-19 04:00' },
    { name: '本周任务', cur: 3, total: 3, refresh_at: '2026-10-19 04:00' },
  ] } } } })
  const marks = byClass(root, 'task-mark')
  assert.equal(marks.length, 3)
  assert.equal(byClass(marks[0], 'ring-value')[0].props['stroke-linecap'], 'round')
  assert.equal(byClass(marks[1], 'ring-value').length, 0)
  assert.equal(byClass(marks[2], 'ring-gauge').length, 0, 'completed task keeps its check')
  assert.deepEqual(byClass(root, 'task-value').map(content), ['50/100 ，未完成', '0/3 ，未完成', '3/3 ，已完成'])
})


test('a date-only deadline counts on its stated day and shows no invented clock time', t => {
  const fixed = Date.parse('2026-10-20T12:00:00+08:00')
  const root = mount(t, Overview, { games: [wuwa], now: fixed, snapshots: { wuthering_waves: { events: { payload: [
    { name: '整日活动', start_date: '2026-10-19', end_date: '2026-10-21', end_precision: 'day' },
  ] } } } })
  assert.match(content(byClass(root, 'ov-deadlines')[0]), /1 项 7 天内结束/)
  assert.match(content(byClass(root, 'ov-next')[0]), /2026-10-21 截止/)
  assert.doesNotMatch(content(byClass(root, 'ov-next')[0]), /2026-10-22|00:00/)
})


test('expired daily completion keeps its old count with an explicit unconfirmed state', t => {
  const root = mount(t, Overview, { games: [wuwa], now, snapshots: { wuthering_waves: { progress: {
    stale: true, state: 'error', fetched_at: '2026-10-16T23:00:00+08:00',
    payload: [{ name: '活跃度', cur: 100, total: 100, refresh_at: '2026-10-17T04:00:00+08:00' }],
  } } } })
  const tasks = byClass(root, 'ov-tasks')[0]
  assert.match(content(tasks), /0 \/1 已确认完成/)
  assert.match(content(tasks), /待更新，当前周期未确认.*100\/100/)
  assert.equal(byClass(tasks, 'task')[0].props.class.includes('done'), false)
})

test('only administrators see 采集与回补; its progress ends by re-reading the overview', async t => {
  const { configureHttpClient } = await import('../http-client.js')
  const { COLLECT_POLL_MS } = await import('../cloud-collect.js')
  const button = root => nodes(root, 'button').find(n => /采集与回补|采集中/.test(content(n)))
  assert.equal(button(mount(t, Overview, { games: [wuwa], now })), undefined)
  assert.equal(button(mount(t, Overview, { games: [wuwa], now, isAdmin: false })), undefined)
  configureHttpClient({ mode: 'cloud' }); t.after(() => configureHttpClient({ mode: 'local' }))
  t.mock.timers.enable({ apis: ['setTimeout', 'Date'] })
  let finished = false
  t.mock.method(globalThis, 'fetch', async (path, options) => new Response(JSON.stringify(
    path.endsWith('/csrf') ? { csrf_token: 'fixture' }
      : options.method === 'POST' ? { games: [{ game_id: 'wuthering_waves', state: 'queued', job_id: 'a', generation: 0 }], private_refresh: { requested: 2, skipped: 0 } }
      : { games: [{ game_id: 'wuthering_waves', queue_state: finished ? 'idle' : 'running', generation: finished ? 1 : 0, outcome: finished ? { state: 'failed', bilibili: 'ok', failed: ['announcement'] } : null }] })))
  let refreshes = 0
  const root = mount(t, Overview, { games: [], now, isAdmin: true, onRefresh: () => refreshes++ })
  assert.equal(button(root).props.disabled, false, 'collection is global, not tied to the admin having game accounts')
  await button(root).props.onClick()
  for (let i = 0; i < 4; i++) { await new Promise(resolve => setImmediate(resolve)); await nextTick() }
  assert.equal(button(root).props.disabled, true)
  assert.match(content(root), /鸣潮 已排队/)
  assert.match(content(root), /2 项私人数据/)
  t.mock.timers.tick(COLLECT_POLL_MS)
  for (let i = 0; i < 4; i++) { await new Promise(resolve => setImmediate(resolve)); await nextTick() }
  assert.match(content(root), /鸣潮 采集中/)
  finished = true
  t.mock.timers.tick(COLLECT_POLL_MS)
  for (let i = 0; i < 4; i++) { await new Promise(resolve => setImmediate(resolve)); await nextTick() }
  assert.match(content(root), /鸣潮 部分来源失败/)
  assert.equal(refreshes, 1)
  assert.equal(button(root).props.disabled, false)
})
