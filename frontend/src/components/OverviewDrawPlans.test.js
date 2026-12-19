import test from 'node:test'
import assert from 'node:assert/strict'
import { reactive, nextTick } from 'vue'
import { loadVue, mount, nodes, content, flushAsyncComponents } from '../test-utils/vue.js'
import { configureHttpClient } from '../http-client.js'
import { createPlan } from '../draw-plan.js'

const component = await loadVue(new URL('./OverviewDrawPlans.vue',import.meta.url))
const now = 1893456000000
const hour = 3600000
function props(game) {
  return reactive({ now, user:'u1', refreshing:{}, snapshots:{}, entries:{},
    cards:[{game_id:game,display_name:game,credentials_configured:true,capabilities:['gacha']}] })
}
function response(name) {
  const plan = createPlan()
  plan.balances.currency = 500
  plan.balances.limited = 1
  plan.targets = [
    {name:'过期',pool:'limited',pulls:5,deadline:now},
    {name,pool:'limited',pulls:6,deadline:now + 30*hour},
    {name:'急件',pool:'weapon',pulls:11,deadline:now + hour},
  ]
  plan.income = [{resource:'limited',amount:1,at:now+hour*24}]
  return Response.json({revision:'v',plan})
}
function source(role, provider='hypergryph') {
  return {role,account:{account_id:'acc',provider,state:'active',roles:[{role_id:role}]}}
}
test('combined owner uses passport only, first active goal, nested deadlines and expired goals',async t=>{
  configureHttpClient({mode:'cloud'})
  t.after(()=>configureHttpClient())
  const input = props('endfield')
  const calls=[]
  t.mock.method(globalThis,'fetch',async path=>{ calls.push(path); return response('甲') })
  input.entries.endfield={...source('profile','skland'),sources:{hypergryph:source('passport')}}
  const root=mount(t,component,input)
  await flushAsyncComponents()
  assert.deepEqual(calls,['/api/accounts/acc/roles/passport/draw-plan'])
  assert.match(content(root),/首要目标 · 甲.*预计还差 3 抽.*即将截止 · 急件/)
  assert.doesNotMatch(content(root),/过期/)
  assert.equal(nodes(root,'a')[0].props.href,'#/game/endfield?tab=gacha')
  input.now+=hour*6
  await nextTick()
  assert.match(content(root),/即将截止 · 甲/)
  assert.doesNotMatch(content(root),/急件/)
  input.now+=24*hour
  await nextTick()
  assert.match(content(root),/均已截止/)
  delete input.entries.endfield.sources.hypergryph
  await nextTick()
  assert.doesNotMatch(content(root),/均已截止/)
  assert.equal(calls.length,1)
})
test('a late response cannot cross owner or authorization changes',async t=>{
  configureHttpClient({mode:'cloud'})
  t.after(()=>configureHttpClient())
  const input=props('nte')
  input.entries.nte=source('old','tajiduo')
  let finish
  t.mock.method(globalThis,'fetch',path=>path.includes('/old/') ? new Promise(resolve=>{finish=resolve}) : response('目标乙'))
  const root=mount(t,component,input)
  input.entries.nte=source('new','tajiduo')
  await flushAsyncComponents()
  finish(response('旧角色'))
  await flushAsyncComponents()
  assert.match(content(root),/目标乙/)
  assert.doesNotMatch(content(root),/旧角色/)
  input.entries.nte.account.state='revoked'
  await nextTick()
  assert.doesNotMatch(content(root),/目标乙/)
})
test('local account requires role and server, refresh re-reads, logged out hides previous budget',async t=>{
  configureHttpClient({mode:'local'})
  const input=props('wuthering_waves')
  input.cards[0].capabilities=['account','resources']
  const calls=[]
  t.mock.method(globalThis,'fetch',async path=>{calls.push(path); return response('首选')})
  const root=mount(t,component,input)
  assert.equal(calls.length,0)
  input.snapshots.wuthering_waves={account:{payload:{extra:{role_id:'r',server_id:'s'}}}}
  await flushAsyncComponents()
  assert.deepEqual(calls,['/api/wuwa/draw-plan'])
  assert.match(content(root),/首选.*预计还差 1 抽/)
  input.refreshing.wuthering_waves=true
  await nextTick()
  input.refreshing.wuthering_waves=false
  await flushAsyncComponents()
  assert.equal(calls.length,2)
  input.cards[0].credentials_configured=false
  await nextTick()
  assert.doesNotMatch(content(root),/首选/)
})
