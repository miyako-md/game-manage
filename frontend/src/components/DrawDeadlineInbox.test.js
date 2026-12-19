import { test } from 'node:test'
import assert from 'node:assert/strict'
import { nextTick } from 'vue'
import { mount, loadVue, nodes, content } from '../test-utils/vue.js'
import { configureHttpClient, setAccountScope } from '../http-client.js'
import { drawPlanClient } from '../draw-plan-api.js'

const Inbox = await loadVue(new URL('./DrawDeadlineInbox.vue', import.meta.url))
test('deadline inbox loads on open, saves only its rule, and ignores unrelated notices',async t=>{
  const saved = {Document:globalThis.Document, ShadowRoot:globalThis.ShadowRoot}
  Object.assign(globalThis, {Document:class {}, ShadowRoot:class {}})
  t.after(() => Object.assign(globalThis, saved))
  const writes = []
  let reads = 0
  const api = {
    rule: async () => { reads++; return {rule:{draw_deadline_hours:null}} },
    save: async hours => { writes.push(hours); return {rule:{draw_deadline_hours:hours}} },
    inbox: async () => ({messages:[
      {id:1,title:'体力已满',body:'无关消息'},
      {id:2,title:'卡池即将截止',body:'目标甲',delivered_at:'2026-12-20T01:00:00Z'},
    ]}),
  }
  const root = mount(t,Inbox,{api})
  assert.equal(reads,0)
  nodes(root,'details')[0].props.onToggle({target:{open:true}})
  await new Promise(resolve => setImmediate(resolve))
  assert.match(content(root),/目标甲/)
  assert.doesNotMatch(content(root),/无关消息/)
  const change = async (index,value) => {
    nodes(root,'input')[index].props['onUpdate:modelValue'](value)
    await nextTick()
  }
  const save = () => nodes(root,'form')[0].props.onSubmit({preventDefault(){}})
  await change(0,true)
  await change(1,169)
  await save()
  assert.deepEqual(writes,[])
  await change(1,72)
  await save()
  await change(0,false)
  await save()
  assert.deepEqual(writes,[72,null])
})

test('combined Endfield reminder writes use the passport and block stale settings', async t=>{
  configureHttpClient({mode:'cloud'})
  t.after(()=>configureHttpClient())
  const calls=[]
  t.mock.method(globalThis,'fetch',async(url,options)=>{
    calls.push([url,options])
    return Response.json(url.endsWith('/csrf')?{csrf_token:'synthetic'}:{rule:{}})
  })
  const hypergryph={provider:'hypergryph',account_id:'passport',role_id:'r'}
  setAccountScope({provider:'skland',account_id:'other',role_id:'s',sources:{hypergryph}})
  const api=drawPlanClient('endfield').reminders
  await api.save(24)
  assert.equal(calls[1][0],'/api/accounts/passport/roles/r/reminders')
  assert.deepEqual(JSON.parse(calls[1][1].body),{draw_deadline_hours:24})
  setAccountScope({...hypergryph,role_id:'r2'})
  assert.throws(()=>api.save(null),/账号已变化/)
  assert.equal(calls.length,2)
})
