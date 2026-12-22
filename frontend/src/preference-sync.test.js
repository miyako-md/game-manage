import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick } from 'vue'
import { loadVue, mount, nodes, content } from './test-utils/vue.js'
import { storedObject } from './preference-sync.js'
import { latestPreferences, loadPreferences, overviewStorageKey, savePreferences } from './overview-planner.js'
import { calendarEventKey, calendarStorageKey } from './calendar-tools.js'

const Overview = await loadVue(new URL('./components/OverviewPage.vue', import.meta.url))
const Calendar = await loadVue(new URL('./components/CalendarPage.vue', import.meta.url))
const games = [{ game_id: 'nte', display_name: '异环', capabilities: ['events'] }]
const now = Date.now(), iso = offset => new Date(now + offset * 86400000).toISOString()
const event = name => ({ name, category: '限时活动', start_at: iso(-1), end_at: iso(2) })

// One browser: every mounted page is a tab, and a write reaches the other tabs only when `deliver` says so.
function browser(t, { readable = true, writable = true } = {}) {
  const data = new Map(), listeners = new Set(), state = { readable, writable }
  const own = name => [name, Object.getOwnPropertyDescriptor(globalThis, name)]
  const previous = ['localStorage', 'addEventListener', 'removeEventListener'].map(own)
  const define = (name, value) => Object.defineProperty(globalThis, name, { configurable: true, writable: true, value })
  define('localStorage', {
    getItem(key) { if (!state.readable) throw new Error('denied'); return data.get(key) ?? null },
    setItem(key, value) { if (!state.writable) throw new Error('denied'); data.set(key, value) },
  })
  define('addEventListener', (type, listener) => { if (type === 'storage') listeners.add(listener) })
  define('removeEventListener', (type, listener) => { if (type === 'storage') listeners.delete(listener) })
  t.after(() => previous.forEach(([name, descriptor]) => descriptor ? Object.defineProperty(globalThis, name, descriptor) : delete globalThis[name]))
  return { data, state, listeners, deliver: async key => { for (const listener of [...listeners]) listener({ key }); await nextTick() } }
}
const button = (root, label) => nodes(root, 'button').find(n => content(n) === label || n.props['aria-label'] === label)
const card = root => { const walk = n => String(n.props.class ?? '').split(/\s+/).includes('event-card') ? [n] : n.children.flatMap(walk); return content(walk(root)[0]) }
async function addTask(root, name) {
  button(root, '＋ 添加待办').props.onClick(); await nextTick()
  nodes(root, 'input').find(n => n.props.type === 'text').props.onInput({ target: { value: name } }); await nextTick()
  nodes(root, 'form')[0].props.onSubmit({ preventDefault() {} }); await nextTick()
}

test('two overview tabs keep each other’s to-dos and hidden modules', async t => {
  const { data } = browser(t)
  const one = mount(t, Overview, { games, now, userScope: 'u' }), two = mount(t, Overview, { games, now, userScope: 'u' })
  await addTask(one, '甲'); await addTask(two, '乙')
  button(one, '自定义首页').props.onClick(); await nextTick()
  nodes(one, 'input')[0].props.onChange(); await nextTick()
  const saved = JSON.parse(data.get(overviewStorageKey('u')))
  assert.deepEqual(saved.tasks.map(task => task.name), ['甲', '乙'])
  assert.equal(saved.hidden.length, 1)
  assert.match(content(one), /乙/)
})

test('two calendar tabs keep each other’s marks, and each mark keeps its other fields', async t => {
  const { data } = browser(t)
  const props = { games, userScope: 'u', snapshots: { nte: { events: { payload: [event('甲'), event('乙')] } } } }
  const key = name => calendarEventKey({ ...event(name), gameId: 'nte' })
  const open = async name => { const root = mount(t, Calendar, { ...props, initialEventKey: key(name) }); await nextTick(); return root }
  const one = await open('甲'), two = await open('乙'), three = await open('甲')
  button(one, '关注').props.onClick(); await nextTick()
  button(two, '标为完成').props.onClick(); await nextTick()
  button(three, '标为完成').props.onClick(); await nextTick()
  const saved = JSON.parse(data.get(calendarStorageKey('u')))
  assert.equal(saved[key('甲')].follow, true)
  assert.equal(saved[key('甲')].done, true)
  assert.equal(saved[key('乙')].done, true)
})

test('an open overview shows to-dos and calendar marks written by another tab', async t => {
  const { data, deliver, listeners } = browser(t)
  const root = mount(t, Overview, { games, now, userScope: 'u', snapshots: { nte: { events: { payload: [event('甲')] } } } })
  assert.ok(listeners.size)
  savePreferences('u', { order: [], hidden: [], tasks: [{ id: 'x', name: '别处添加', daily: true }] })
  await deliver(overviewStorageKey('someone-else')); assert.doesNotMatch(content(root), /别处添加/)
  await deliver(overviewStorageKey('u')); assert.match(content(root), /别处添加/)
  assert.doesNotMatch(card(root), /已完成/)
  data.set(calendarStorageKey('u'), JSON.stringify({ [calendarEventKey({ ...event('甲'), gameId: 'nte' })]: { done: true } }))
  await deliver(calendarStorageKey('u')); assert.match(card(root), /已完成/)
})

test('an open calendar follows marks written by another tab', async t => {
  const { data, deliver } = browser(t)
  const key = calendarEventKey({ ...event('甲'), gameId: 'nte' })
  const root = mount(t, Calendar, { games, userScope: 'u', initialEventKey: key, snapshots: { nte: { events: { payload: [event('甲')] } } } })
  await nextTick(); assert.ok(button(root, '标为完成'))
  data.set(calendarStorageKey('u'), JSON.stringify({ [key]: { done: true } }))
  await deliver(calendarStorageKey('u')); assert.ok(button(root, '已完成'))
  data.clear(); await deliver(null); assert.ok(button(root, '标为完成'))
})

test('changes survive in the open page while the browser refuses to save', async t => {
  const { state, data, deliver } = browser(t)
  const root = mount(t, Overview, { games, now, userScope: 'u' })
  await addTask(root, '已保存'); state.writable = false
  await addTask(root, '未保存一'); await addTask(root, '未保存二'); await deliver(overviewStorageKey('u'))
  for (const name of ['已保存', '未保存一', '未保存二']) assert.match(content(root), new RegExp(name))
  state.writable = true; await addTask(root, '恢复后')
  assert.deepEqual(JSON.parse(data.get(overviewStorageKey('u'))).tasks.map(task => task.name), ['已保存', '未保存一', '未保存二', '恢复后'])
})

test('missing, damaged or unreadable storage never replaces the copy in memory', () => {
  const current = { order: ['nte'], hidden: [], tasks: [] }, storage = value => ({ getItem: () => value })
  for (const value of [null, '{', '[]', '"text"']) {
    assert.equal(latestPreferences('u', current, storage(value)), current)
    assert.equal(storedObject('k', storage(value)), null)
  }
  assert.equal(latestPreferences('u', current, { getItem() { throw new Error('denied') } }), current)
  assert.deepEqual(latestPreferences('u', current, storage('{"order":["endfield"]}')).order, ['endfield'])
  assert.deepEqual(loadPreferences('u', storage('{')).order, [])
})
