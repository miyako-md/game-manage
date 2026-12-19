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
    qqRule: async () => { throw Error('QQ unavailable') },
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
  assert.match(content(root),/无法读取 QQ/)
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
  await api.qqRule()
  const rule={enabled:true,hours:36,quiet_start:'22:30',quiet_end:'06:15'}
  await api.saveQq({...rule,bound:true})
  const url='/api/accounts/passport/roles/r/reminders/qq-draw'
  const qqCalls=calls.filter(([path])=>path===url)
  assert.equal(qqCalls.length,2)
  assert.equal(qqCalls[1][1].method,'PUT')
  assert.deepEqual(JSON.parse(qqCalls[1][1].body),rule)
  const before=calls.length
  setAccountScope({...hypergryph,role_id:'r2'})
  assert.throws(()=>api.save(null),/账号已变化/)
  assert.throws(()=>api.saveQq(rule),/账号已变化/)
  assert.equal(calls.length,before)
})

test('QQ opt-in requires binding, accepts overnight and equal times and can always be disabled',async t=>{
  const saved = {Document:globalThis.Document, ShadowRoot:globalThis.ShadowRoot}
  Object.assign(globalThis, {Document:class {}, ShadowRoot:class {}})
  t.after(() => Object.assign(globalThis, saved))
  let bound=false
  const writes=[]
  const root=mount(t,Inbox,{api:{
    rule: async()=>({rule:{draw_deadline_hours:12}}),
    inbox: async()=>({messages:[]}),
    qqRule: async()=>({bound,enabled:false,hours:24,quiet_start:'23:00',quiet_end:'07:00'}),
    saveQq: async data=>{writes.push({...data});return data},
  }})
  const change=async(i,value)=>{
    nodes(root,'input')[i].props['onUpdate:modelValue'](value)
    await nextTick()
  }
  const save=()=>nodes(root,'form')[1].props.onSubmit({preventDefault(){}})
  nodes(root,'details')[0].props.onToggle({target:{open:true}})
  await new Promise(resolve=>setImmediate(resolve))
  assert.match(content(root),/没有可用的 QQ 绑定/)
  assert.ok(nodes(root,'input')[2].props.disabled)
  bound=true
  nodes(root,'button').at(-1).props.onClick()
  await new Promise(resolve=>setImmediate(resolve))
  assert.ok(!nodes(root,'input')[2].props.disabled)
  await change(2,true)
  await change(3,1.5)
  await save()
  assert.equal(writes.length,0)
  await change(3,168)
  await change(4,'22:30')
  await save()
  assert.match(content(root),/已开启 QQ 私聊提醒/)
  assert.deepEqual(writes[0],{bound:true,enabled:true,hours:168,quiet_start:'22:30',quiet_end:'07:00'})
  await change(5,'22:30')
  await save()
  await change(3,'')
  await change(2,false)
  await save()
  assert.deepEqual(writes[2],{...writes[1],enabled:false,hours:168,quiet_end:'22:30'})
  assert.match(content(root),/已关闭 QQ 私聊提醒/)
})
