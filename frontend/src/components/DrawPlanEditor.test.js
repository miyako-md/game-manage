import { test } from 'node:test'
import assert from 'node:assert/strict'
import { nextTick, reactive } from 'vue'
import { loadVue, mount, nodes, content, choose } from '../test-utils/vue.js'
import { createPlan } from '../draw-plan.js'

const Editor = await loadVue(new URL('./DrawPlanEditor.vue', import.meta.url))
const button = (root, name) => nodes(root,'button').find(node => content(node) === name)
const click = async (root, name) => { button(root,name).props.onClick(); await nextTick() }
const submit = root => nodes(root,'form')[0].props.onSubmit({preventDefault(){}})
const deadline = Date.now() + 86400000
const entry = (name, pool = 'limited') => ({name, deadline, pool, pulls:11})

test('calibration keeps unknown balances and explicit zeros, and resets on successful save', async t => {
  const plan = createPlan('nte')
  const changes = []
  const props = reactive({game:'nte',plan,onSave:value => { props.plan = value },onDirty:value => changes.push(value)})
  const root = mount(t,Editor,props)
  await click(root,'编辑规划')
  const fields = nodes(root,'input')
  assert.equal(fields.length,4)
  fields[0].props.onInput({target:{value:'0',valueAsNumber:0}})
  await nextTick()
  assert.equal(plan.balances.currency,null)
  assert.equal(button(root,'保存规划').props.disabled,false)
  submit(root)
  await nextTick()
  assert.equal(props.plan.balances.currency,0)
  assert.equal(props.plan.balances.weapon,null)
  assert.ok(props.plan.calibratedAt > 0)
  assert.deepEqual(changes,[true,false])
  assert.equal(nodes(root,'form').length,0)
})

test('goal reordering, changing pool, and deleting income keep original calibration time', async t => {
  const previous = { Document:globalThis.Document, ShadowRoot:globalThis.ShadowRoot }
  Object.assign(globalThis, { Document:class {}, ShadowRoot:class {} })
  t.after(() => Object.assign(globalThis,previous))
  let saved
  const plan = createPlan('endfield')
  Object.assign(plan, {calibratedAt:123456789,targets:[entry('甲'), entry('乙')],income:[{resource:'weapon',amount:1980,at:deadline}]})
  plan.balances.weapon = 1980
  const root = mount(t,Editor,{game:'endfield',plan,onSave:value=>{ saved = value }})
  await click(root,'编辑规划')
  await click(root,'下移')
  choose(root,'目标卡池 1','weapon')
  await nextTick()
  assert.match(content(root), /含预计 20 \/ 20 抽/)
  nodes(root,'button').find(b=>b.props['aria-label']==='移除收入 1').props.onClick()
  await nextTick()
  assert.match(content(root), /预计缺口 10 抽/)
  submit(root)
  assert.equal(saved.calibratedAt,123456789)
  assert.deepEqual(saved.targets,[entry('乙','weapon'),entry('甲')])
  assert.equal(saved.income.length,0)
  assert.equal(plan.income.length,1)
})

test('unfinished targets and incomes cannot be saved, cancellation drops draft', async t => {
  const root = mount(t,Editor,{game:'wuthering_waves',plan:createPlan(),onSave:()=>assert.fail()})
  await click(root,'编辑规划')
  assert.match(content(root),/计入可兑换的月相/)
  await click(root,'添加目标')
  await click(root,'添加收入')
  assert.equal(button(root,'保存规划').props.disabled,true)
  submit(root)
  await click(root,'取消')
  await click(root,'编辑规划')
  assert.equal(nodes(root,'input').length,6)
})
