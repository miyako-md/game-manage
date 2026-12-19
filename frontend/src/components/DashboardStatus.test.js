import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTick } from 'vue'
import { loadVue, mount, content } from '../test-utils/vue.js'
import { configureHttpClient } from '../http-client.js'

const Status = await loadVue(new URL('./DashboardStatus.vue', import.meta.url))
test('administrator warnings show recovery action and distinguish queue and backup', async t => {
  configureHttpClient({mode:'cloud'})
  t.after(() => configureHttpClient({mode:'local'}))
  const calls=[]
  t.mock.method(globalThis,'fetch',async path => {
    calls.push(path)
    return new Response(JSON.stringify({
      games:{nte:{state:'warning',issues:['公告版本落后'],recovery:'下轮回补一次'}},
      backup:{state:'ok',message:'任务成功'},queue:{state:'warning',message:'超过 5 分钟未拉取'}
    }))
  })
  const root=mount(t,Status)
  await new Promise(resolve => setImmediate(resolve))
  await nextTick()
  assert.deepEqual(calls,['/api/admin/dashboard-status'])
  assert.match(content(root),/异环、QQ 群通知 需处理/)
  assert.match(content(root),/下轮回补一次/)
  assert.match(content(root),/每日备份 正常 任务成功/)
})
