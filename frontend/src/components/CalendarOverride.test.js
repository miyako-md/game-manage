import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick } from 'vue'
import { loadVue, mount, nodes, content } from '../test-utils/vue.js'
import { configureHttpClient, requestJson } from '../http-client.js'

const Override = await loadVue(new URL('./CalendarOverride.vue', import.meta.url))
const event = {gameId:'nte',event_key:'k',start_at:'2026-12-16T10:00:00+08:00',
  end_at:'2026-12-31T20:59:00Z',end_precision:'manual'}

test('override is cloud-only and requires a public event key', t => {
  assert.equal(nodes(mount(t,Override,{event}), 'button').length,0)
  configureHttpClient({mode:'cloud'})
  t.after(()=>configureHttpClient())
  assert.equal(nodes(mount(t,Override,{event:{}}), 'button').length,0)
})

test('override writes Beijing time with CSRF and explicit reset, then requests a fresh view', async t => {
  configureHttpClient({mode:'cloud'})
  t.after(()=>configureHttpClient())
  let saved = 0
  const writes = []
  t.mock.method(globalThis,'fetch',async (path,opts) => {
    if (path === '/api/identity/csrf') return Response.json({csrf_token:'token'})
    writes.push([path, opts.method, opts.headers['X-CSRF-Token'], JSON.parse(opts.body)])
    return Response.json({ok:true})
  })
  const root = mount(t,Override,{event,onSaved:()=>saved++})
  const input = nodes(root,'input')[0]
  assert.equal(input.props.value,'2027-01-01T04:59')
  const submit = () => nodes(root,'form')[0].props.onSubmit({preventDefault(){}})
  input.props.onInput({target:{value:'2026-12-16T09:59'}})
  await submit()
  assert.equal(writes.length,0)
  input.props.onInput({target:{value:'2027-01-03T10:30'}})
  await submit()
  await nextTick()
  assert.deepEqual(writes,[['/api/admin/calendar-override','POST','token',{game:'nte',event_key:'k',end_at:'2027-01-03T10:30:00+08:00'}]])
  await nodes(root,'button').find(n=>content(n)==='恢复自动时间').props.onClick()
  assert.equal(writes[1][3].end_at,null)
  assert.equal(saved,2)
  await assert.rejects(requestJson('/api/admin/calendar-override'))
})
