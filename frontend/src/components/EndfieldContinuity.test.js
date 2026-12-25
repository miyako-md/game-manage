import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick, reactive } from 'vue'
import { loadVue,mount,content,nodes,choose } from '../test-utils/vue.js'
const Dashboard=await loadVue(new URL('./EndfieldDashboard.vue',import.meta.url))
const Card=await loadVue(new URL('./GameCard.vue',import.meta.url))
const flush=async()=>{await new Promise(setImmediate);await nextTick()}
const button=(root,label)=>nodes(root,'button').find(n=>content(n)===label)
const response=value=>new Response(JSON.stringify(value))
const fetched_at='2026-10-15T01:02:00Z'
const observed={kind:'war',fetched_at,records:[{name:'已有战争资料',stars:0,weeks:[]}]}
const status={connected:true,roles:[{role_id:'a',server_id:'1'},{role_id:'b',server_id:'1'}],selected_role_id:'a',selected_server_id:'1'}
test('Dashboard reread retains same-category data and original time after transport failure, then replaces it with successful empty data',async t=>{
 let mode='normal', calls=0
 t.mock.method(globalThis,'fetch',async url=>{
  if(url.endsWith('/status'))return response(status)
  if(url.includes('/challenges')){calls++;if(mode==='fail')throw new Error('合成网络失败');return response(mode==='empty'?{kind:'war',fetched_at:'2026-10-15T04:05:00Z',records:[]}:observed)}
  return response({})
 })
 const root=mount(t,Dashboard,{initialSection:'challenges'});await flush();await flush()
 assert.match(content(root),/已有战争资料/);mode='fail'
 await button(root,'重新读取战争').props.onClick();await flush()
 assert.match(content(root),/已有资料待更新.*暂时无法连接服务.*上次成功资料/);assert.match(content(root),/2026-10-15 09:02/);assert.match(content(root),/已有战争资料/)
 mode='empty';await button(root,'重新读取战争').props.onClick();await flush()
 assert.match(content(root),/2026-10-15 12:05/);assert.match(content(root),/本次返回没有战争记录/);assert.doesNotMatch(content(root),/已有战争资料|已有资料待更新/);assert.equal(calls,3)
})
test('Dashboard category and role switches invalidate late challenge results',async t=>{
 let finishWar,finishMonument,currentStatus=status
 t.mock.method(globalThis,'fetch',async url=>{
  if(url.endsWith('/status'))return response(currentStatus)
  if(url.endsWith('/role')){currentStatus={...status,selected_role_id:'b'};return response(currentStatus)}
  if(url.endsWith('kind=war'))return new Promise(resolve=>{finishWar=()=>resolve(response(observed))})
  if(url.endsWith('kind=monument'))return new Promise(resolve=>{finishMonument=()=>resolve(response({...observed,kind:'monument',records:[{name:'迟到丰碑'}]}))})
  return response({})
 })
 const root=mount(t,Dashboard,{initialSection:'challenges'});await flush();await flush()
 button(root,'丰碑').props.onClick();await flush();finishWar();await flush()
 assert.doesNotMatch(content(root),/已有战争资料/)
 const oldRole=finishMonument
 choose(root,'森空岛角色','b:1');await flush()
 oldRole();await flush();assert.doesNotMatch(content(root),/已有战争资料|迟到丰碑/)
})
test('Dashboard first challenge failure is not rendered as an empty success',async t=>{
 t.mock.method(globalThis,'fetch',async url=>{if(url.endsWith('/status'))return response(status);if(url.includes('/challenges'))throw new Error('首次失败');return response({})})
 const root=mount(t,Dashboard,{initialSection:'challenges'});await flush();await flush()
 assert.match(content(root),/暂时无法连接服务.*尚无可显示的已采集资料/);assert.doesNotMatch(content(root),/暂无挑战记录|本次返回没有战争记录/)
})
const game={game_id:'endfield',display_name:'终末地',credentials_configured:true,capabilities:['account','gacha']}
const account={payload:{schema_version:1,role_id:'p',nickname:'鹰角甲'}}
const gacha={fetched_at,stale:true,payload:{schema_version:1,role_id:'p',total:123,report:{schema_version:1,role_id:'p',total:123,six_star:0,five_star:2,free:0,pending:true},pools:[]}}
test('formal GameCard overview passes local auth gate, keeps Eagle identity separate and forwards original refresh/detail',async t=>{
 t.mock.method(globalThis,'fetch',async()=>response({connected:false,roles:[]}))
 let refresh=0
 const props=reactive({game,externalSnapshots:{account,gacha},authAccount:{configured:true,state:'connected'},initialSection:'overview',onRefresh:()=>refresh++})
 const root=mount(t,Card,props);await flush()
 assert.match(content(root),/鹰角通行证 · 鹰角甲/);assert.match(content(root),/已记录寻访 123/);assert.match(content(root),/2026-10-15 09:02/)
 button(root,'刷新寻访数据').props.onClick();assert.equal(refresh,1)
 button(root,'查看寻访详情 →').props.onClick();await flush();assert.match(content(root),/寻访记录/)
 props.authAccount={configured:true,state:'expired'};await flush();assert.doesNotMatch(content(root),/鹰角甲|已记录寻访 123/)
 assert.equal(nodes(root,'button').find(n=>content(n)==='导出记录'),undefined)
})
