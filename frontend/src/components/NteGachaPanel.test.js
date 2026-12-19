import test from 'node:test'
import assert from 'node:assert/strict'
import { reactive, nextTick } from 'vue'
import { loadVue, mount, nodes, content, flushAsyncComponents } from '../test-utils/vue.js'

const Card = await loadVue(new URL('./GameCard.vue', import.meta.url))
const CloudCard = await loadVue(new URL('./CloudGameCard.vue', import.meta.url))
const button = (root, label) => nodes(root, 'button').find(node => content(node).includes(label))

test('cloud gacha shortcut refreshes only community statistics, preserving whole-game refresh', async t => {
  const calls = []
  const props = reactive({
    account: { provider:'tajiduo', state:'active', account_id:'test', capabilities:['gacha'] },
    section:'gacha', role:'example', refreshing:false, onRefresh:cap => calls.push(cap),
  })
  const root = mount(t, CloudCard, props)
  await flushAsyncComponents()
  assert.doesNotMatch(content(root), /本机同步/)
  button(root, '同步社区统计').props.onClick()
  button(root, '立即同步').props.onClick()
  assert.deepEqual(calls, ['gacha', undefined])
  props.refreshing = true
  await nextTick()
  assert.ok(button(root, '正在同步').props.disabled)
  props.refreshing = false
  props.account.state = 'expired'
  await nextTick()
  assert.ok(button(root, '同步社区统计').props.disabled)
  assert.match(content(root), /请先登录塔吉多社区/)
})

test('local gacha describes full refresh scope and opens import without a second disclosure', async t => {
  const calls = []
  t.mock.method(globalThis,'fetch',async (url, init) => {
    calls.push(init?.method || 'GET')
    return new Response(JSON.stringify({ pools:[], records:[], rules:[], total:0, total_records:0 }))
  })
  const root = mount(t, Card, {
    game: { game_id:'nte', display_name:'异环', capabilities:['gacha'], credentials_configured:true },
    externalSnapshots:{account:{payload:{role_id:'example'}}},
  })
  await flushAsyncComponents()
  assert.match(content(root), /本机同步会同时刷新异环其他数据/)
  assert.deepEqual(calls, [])
  button(root, '导入逐抽记录').props.onClick()
  await flushAsyncComponents()
  const dialog = nodes(root, 'dialog')[0]
  assert.ok(nodes(dialog, 'details').find(node => node.props.class.includes('import-panel'))?.props.open)
  assert.ok(nodes(dialog, 'input').some(node => node.props.type === 'file'))
  assert.ok(calls.every(method => method === 'GET'))
})
