import test from 'node:test'
import assert from 'node:assert/strict'
import { reactive } from 'vue'
import { mount, loadVue, nodes, content, flushAsyncComponents } from '../test-utils/vue.js'

const Page = await loadVue(new URL('./ArchiveDashboard.vue',import.meta.url))
async function setup(t,gameId,props={}){
  // The lightweight Vue renderer has no DOM constructors for v-model updates.
  const previous = { Document:globalThis.Document, ShadowRoot:globalThis.ShadowRoot }
  Object.assign(globalThis,{ Document:class {}, ShadowRoot:class {} })
  t.after(()=>Object.assign(globalThis,previous))
  const calls=[]
  t.mock.method(globalThis,'fetch',async path=>{ calls.push(path);return Response.json({profiles:[]}) })
  const root = mount(t,Page,{gameId,...props})
  await flushAsyncComponents()
  async function click(title) {
    const button=nodes(root,'button').find(n=>content(n)===title)
    assert.ok(button,title)
    button.props.onClick()
    await flushAsyncComponents()
  }
  return {root,click,calls}
}
test('a new saved Star Rail UID cannot display the previous role’s stats',async t=>{
  const Summary=await loadVue(new URL('./ArchiveRailSummary.vue',import.meta.url))
  const vm=reactive({
    portal:{available:true,regions:{cn:{bound:true,saved:true,uid:'100001111'}}},
    officialStats:{region:'cn',uid:'100001111',recent:[],pools:[{label:'角色活动跃迁',pity:37}]},
  })
  const root=mount(t,Summary,{vm,region:'cn'})
  assert.match(content(root),/角色活动跃迁/)
  vm.portal.regions.cn={bound:true,saved:true,uid:'100002222'}
  await flushAsyncComponents()
  assert.match(content(root),/已保存本机连接 · UID 100002222/)
  assert.doesNotMatch(content(root),/角色活动跃迁|100001111/)
  vm.portal.regions.cn={bound:false,saved:false,uid:''}
  await flushAsyncComponents()
  assert.doesNotMatch(content(root),/角色活动跃迁|100002222/)
})
test('offline preview never loads the archive, opens a file or writes data',async t=>{
  const {root,click,calls}=await setup(t,'star_rail',{demoOnly:true})
  assert.match(content(root),/549/)
  assert.doesNotMatch(content(root),/退出演示/)
  await click('导入与备份')
  assert.match(content(root),/UIGF/)
  assert.equal(nodes(root,'input').length,0)
  assert.deepEqual(calls,[])
})
test('offline file uses the same charts and cannot save its budget or reach the API',async t=>{
  const sampleProfile={uid:'721',timezone:8,records:[
    {id:'321',pool:'11',time:'2026-05-20 11:00:00',rank:5,name:'银狼',order:0,banner:'角色活动跃迁'},
  ]}
  const {root,click,calls}=await setup(t,'star_rail',{demoOnly:true,sampleProfile})
  assert.match(content(root),/试读 · UID 721/)
  assert.match(content(root),/银狼/)
  assert.doesNotMatch(content(root),/演示数据|退出演示/)
  await click('攒抽规划')
  assert.doesNotMatch(content(root),/保存规划/)
  await click('导入与备份')
  assert.equal(nodes(root,'input').length,0)
  assert.deepEqual(calls,[])
})
for (const id of ['arknights','star_rail']) test(id+' demo is opt-in, browsable and makes no writes',async t=>{
  const {root,click,calls}=await setup(t,id)
  assert.doesNotMatch(content(root),/549/)
  await click('查看演示')
  assert.match(content(root),/549/)
  assert.match(content(root),/出货间隔/)
  await click('逐抽明细')
  assert.match(content(root),/下一页/)
  await click('攒抽规划')
  assert.match(content(root),/目标缺口/)
  assert.match(content(root),id==='arknights'? /十连寻访凭证/:/常驻池可用通票/)
  await click('退出演示')
  assert.doesNotMatch(content(root),/549/)
  assert.ok(calls.every(p=>p.endsWith('/profiles')))
  await click('导入与备份')
  assert.match(content(root),id==='arknights'? /官网助手/:/UIGF/)
})
