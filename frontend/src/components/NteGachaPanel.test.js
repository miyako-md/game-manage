import test from 'node:test'
import assert from 'node:assert/strict'
import { loadVue, mount, nodes, content, flushAsyncComponents } from '../test-utils/vue.js'

const Card = await loadVue(new URL('./GameCard.vue', import.meta.url))
const button = (root, label) => nodes(root, 'button').find(node => content(node).includes(label))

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
