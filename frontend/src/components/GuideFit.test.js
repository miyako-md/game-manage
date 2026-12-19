import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick, reactive } from 'vue'
import { configureHttpClient } from '../http-client.js'
import { loadVue, mount, content, nodes, flushAsyncComponents } from '../test-utils/vue.js'
import catalog from '../../../src/game_assistant/endfield_guides.json' with { type:'json' }

const Fit = await loadVue(new URL('./GuideFit.vue', import.meta.url))
const Guides = await loadVue(new URL('./EndfieldGuides.vue', import.meta.url))
const sample = catalog.guides.find(g => g.teams?.length && g.weapons?.length)

test('guide provenance flags old checks, never matches an unreviewed draft', async t => {
  const props = reactive({
    source:'攻略作者', version:'V1.3', checked:'2020-01-01', coverage:'待核对', reviewed:false,
    game:'endfield', guide:sample, roles:[{name:sample.name}],
  })
  const root = mount(t, Fit, props)
  assert.match(content(root), /V1.3.*攻略作者.*核查于 2020-01-01/)
  assert.match(content(root), /90 天/)
  assert.ok(!content(root).includes(sample.weapons[0]))
  props.updated = true
  props.reviewed = true
  await nextTick()
  assert.match(content(root), /有更新待核对/)
  assert.ok(content(root).includes(sample.weapons[0]))
  assert.ok(content(root).includes('✓ ' + sample.name))
  props.roles = []
  await nextTick()
  assert.doesNotMatch(content(root), /✓/)
})

test('Endfield guide opens for the selected operator and avoids a false match for unknown operators', async t => {
  const props = reactive({payload:{operators:[{id:'local', name:sample.name}]}, operatorId:'local', cloud:false})
  const root = mount(t, Guides, props)
  assert.ok(content(root).includes(sample.advice))
  assert.ok(nodes(root,'a').some(node=>node.props.href===sample.url))
  props.payload = {operators:[{id:'local', name:'未收录干员'}]}
  await nextTick()
  assert.match(content(root), /暂未收录「未收录干员」/)
  assert.ok(!content(root).includes(sample.advice))
  nodes(root,'input').find(n=>n.props.type==='checkbox').props['onUpdate:modelValue'](true)
  await nextTick()
  assert.equal(nodes(root,'button').length,0)
})

test('Endfield public candidates stay separate from the guide and ignore unsafe links', async t => {
  configureHttpClient({mode:'cloud'})
  t.after(()=>configureHttpClient())
  t.mock.method(globalThis,'fetch',async path=>{
    assert.equal(path,'/api/public/endfield/guides')
    return new Response(JSON.stringify({new_posts:[
      {url:'https://www.bilibili.com/video/BV1example/', title:'新帖样例'},
      {url:'javascript:alert(1)', title:'无效帖子'},
    ]}))
  })
  const root=mount(t,Guides,{cloud:true})
  await flushAsyncComponents()
  assert.match(content(root), /1 篇待核对.*新帖样例/)
  assert.doesNotMatch(content(root), /无效帖子/)
  assert.ok(content(root).includes(catalog.guides[0].advice))
})
