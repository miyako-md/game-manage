import { test } from 'node:test'
import assert from 'node:assert/strict'
import { nextTick } from 'vue'
import { loadVue, mount, nodes, content } from '../test-utils/vue.js'
import { createPlan } from '../draw-plan.js'
import { percent, pityProblem } from '../draw-odds.js'

const Editor = await loadVue(new URL('./DrawPlanEditor.vue', import.meta.url))
const button = (root,name) => nodes(root,'button').find(node => content(node) === name)
const click = async (root,name) => { button(root,name).props.onClick(); await nextTick() }
const toggle = async (root,i,checked=true) => {
  nodes(root,'input').filter(n=>n.props.type==='checkbox')[i].props.onChange({target:{checked}})
  await nextTick()
}
const input = async (root,i,valueAsNumber) => {
  nodes(root,'input').filter(n=>n.props.type==='number')[i].props.onInput({target:{valueAsNumber}})
  await nextTick()
}
const common = {base:0.008,hard:80,step:1,up:0.5,fields:['pity']}
const rules = {
  limited:{...common,label:'活动角色',fields:['pity','guaranteed']},
  standard:{...common,label:'常驻角色',up:null},
  weapon:{...common,label:'武器',step:10,cap:80,fields:['pity','progress','used']},
}
const response = {
  selected:{pulls:10,probability:0.5,next:0.1,remaining:1,targetRemaining:81},
  targets:[{index:0,name:'甲',pool:'limited',projected:20,required:30,probability:0.6,advice:'优先保留'}],
  simulation:{pulls:10,hit:true,events:[{pull:2,up:true}],state:{pity:8}},joint:0.6,
}

test('simulation uses the draft and does not save or overwrite manual state', async t=>{
  const plan=createPlan()
  let saved, args
  const root=mount(t,Editor,{game:'wuthering_waves',plan,rules,
    analyze:async (...a)=>{args=a;return response},onSave:p=>{saved=p}})
  assert.match(content(root),/保底状态未知/)
  await toggle(root,0)
  await input(root,0,79)
  await toggle(root,1)
  await click(root,'模拟抽卡')
  await nextTick()
  assert.deepEqual(args.slice(1),['limited',10,true])
  assert.match(content(root),/第 2 抽 · UP/)
  assert.match(content(root),/全部达成约 60%/)
  assert.match(content(root),/优先保留/)
  assert.equal(saved,undefined)
  await click(root,'保存保底校准')
  assert.deepEqual(saved.pity,{limited:{pity:79,guaranteed:true}})
  assert.equal(saved.calibratedAt,null)
  assert.equal(plan.pity,undefined)
})

test('batch calibration validates caps, resets used progress and can be discarded', async t=>{
  const root=mount(t,Editor,{game:'endfield',plan:createPlan(),rules,analyze:async()=>response})
  await click(root,'武器申领')
  await toggle(root,0)
  await input(root,0,15)
  assert.equal(button(root,'保存保底校准').props.disabled,true)
  await input(root,0,20)
  assert.match(content(root),/不能超过进度/)
  await input(root,1,80)
  assert.equal(button(root,'模拟抽卡').props.disabled,true)
  await toggle(root,1)
  assert.equal(button(root,'模拟抽卡').props.disabled,false)
  await input(root,1,11)
  assert.equal(button(root,'模拟抽卡').props.disabled,true)
  await click(root,'取消校准')
  assert.equal(button(root,'保存保底校准'),undefined)
})

test('pool switch discards a delayed result and uses known funds',async t=>{
  let resolve
  const plan=createPlan()
  plan.balances.weapon=27
  const root=mount(t,Editor,{game:'nte',plan,rules,analyze:()=>new Promise(r=>{resolve=r})})
  await click(root,'计算概率与目标')
  await click(root,'弧盘')
  resolve(response)
  await nextTick()
  await nextTick()
  assert.doesNotMatch(content(root),/多目标决策/)
  assert.match(content(root),/带入现有 20 抽/)
  assert.equal(button(root,'计算概率与目标').props.disabled,false)
})

test('soft probabilities never round to certainty, invalid progress blocks saving across pools',()=>{
  assert.equal(percent(0.999999),'>99.99%')
  assert.equal(percent(1),'100%')
  assert.equal(percent(0.000001),'<0.01%')
  assert.match(pityProblem(rules,{limited:{pity:80}}),/垫抽/)
  assert.match(pityProblem(rules,{weapon:{pity:0,progress:11}}),/整十数/)
})
