import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick } from 'vue'
import { configureHttpClient } from '../http-client.js'
import { loadVue, mount, nodes, content } from '../test-utils/vue.js'

const Screenshot = await loadVue(new URL('./NteScreenshotImport.vue', import.meta.url))
function setup(t, mode) {
  configureHttpClient({mode})
  const previous = globalThis.location
  globalThis.location = {hostname:'127.0.0.1'}
  t.after(()=>{ globalThis.location = previous; configureHttpClient() })
  return mount(t,Screenshot,{})
}
test('local screenshots use the private HTTP broker and cancellation drops a late response',async t=>{
  const root=setup(t,'local')
  let finish,request
  t.mock.method(globalThis,'fetch',(path,init)=>{
    request={path,init}
    return new Promise(resolve=>{finish=resolve})
  })
  const file=new File(['synthetic'],'example.png',{type:'image/png'})
  const pending=nodes(root,'input')[0].props.onChange({target:{files:[file]}})
  await new Promise(setImmediate)
  assert.equal(request.path,'/api/nte/gacha/screenshot')
  assert.equal(request.init.body,file)
  assert.equal(request.init.headers['X-Game-Assistant'],'1')
  assert.equal(request.init.credentials,'omit')
  assert.equal(request.init.redirect,'error')
  nodes(root,'button').find(n=>content(n)==='取消识别').props.onClick()
  assert.equal(request.init.signal.aborted,true)
  finish(new Response(JSON.stringify({page:1,rows:[]})))
  await pending
  await nextTick()
  assert.doesNotMatch(content(root),/example.png|合并后/)
})
test('cloud mode offers browser-only input for screenshots and video',t=>{
  const root=setup(t,'cloud')
  assert.equal(nodes(root,'input').length,2)
})
