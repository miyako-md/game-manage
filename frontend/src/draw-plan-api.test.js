import test from 'node:test'
import assert from 'node:assert/strict'
import { configureHttpClient, setAccountScope } from './http-client.js'
import { drawPlanClient } from './draw-plan-api.js'

function network(t, mode) {
  configureHttpClient({mode})
  t.after(() => configureHttpClient())
  const calls = []
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    calls.push([url, options])
    return Response.json(url.endsWith('/csrf') ? {csrf_token:'fake'} :
      options.method === 'POST' ? {selected:{}, targets:[]} : {revision:'r1',plan:null})
  })
  return calls
}
const passport = {provider:'hypergryph', account_id:'account', role_id:'role/one', version:1}
test('uses the passport role for a combined page and rejects stale saves before transport', async t => {
  const calls = network(t, 'cloud')
  const skland = {provider:'skland',account_id:'other',role_id:'role2'}
  setAccountScope({...skland,sources:{skland,hypergryph:passport}})
  const client = drawPlanClient('endfield')
  await client.load()
  await client.save('r1', {targets:[]})
  const path = '/api/accounts/account/roles/role%2Fone/draw-plan'
  assert.deepEqual(calls.map(([url])=>url), [path,'/api/identity/csrf',path])
  assert.equal(calls[2][1].headers['X-CSRF-Token'],'fake')
  assert.equal(calls[2][1].method,'PUT')
  assert.deepEqual(JSON.parse(calls[2][1].body),{revision:'r1',plan:{targets:[]}})
  setAccountScope({...passport,version:2})
  await assert.rejects(client.save('r1',{}),/账号已变化/)
  setAccountScope(skland)
  assert.throws(()=>drawPlanClient('endfield'),/当前角色不可用/)
  assert.equal(calls.length,3)
})
test('role switch during CSRF acquisition cancels old plan writes',async t=>{
  const calls=network(t,'cloud')
  setAccountScope({provider:'kuro',account_id:'a',role_id:'r'})
  const pending=drawPlanClient('wuthering_waves').save('rev',{})
  setAccountScope({provider:'kuro',account_id:'a',role_id:'new'})
  await assert.rejects(pending,{name:'AbortError'})
  assert.equal(calls.length,1)
})
test('all local plan writes use the existing private request layer',async t=>{
  const calls=network(t,'local')
  for(const game of ['nte','wuthering_waves','endfield']) await drawPlanClient(game).save('r',{})
  assert.deepEqual(calls.map(([url])=>url),['/api/nte/draw-plan','/api/wuwa/draw-plan','/api/endfield/draw-plan'])
  assert.ok(calls.every(([,opts])=>opts.headers['X-Game-Assistant']==='1'))
})

test('analysis is revision-bound and uses the same role and CSRF policy as edits',async t=>{
  const calls=network(t,'cloud')
  setAccountScope(passport)
  const client=drawPlanClient('endfield')
  const plan={pity:{weapon:{pity:20}}}
  await client.analyze('rev',plan,'weapon',10,true)
  const [url,options]=calls.at(-1)
  assert.equal(url,'/api/accounts/account/roles/role%2Fone/draw-plan')
  assert.equal(options.headers['X-CSRF-Token'],'fake')
  assert.deepEqual(JSON.parse(options.body),{revision:'rev',plan,pool:'weapon',pulls:10,simulate:true})
  setAccountScope({...passport,version:2})
  await assert.rejects(client.analyze('rev',plan,'weapon',10),/账号已变化/)
  assert.equal(calls.length,2)
})
