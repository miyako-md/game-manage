import { test } from 'node:test'
import assert from 'node:assert/strict'
import { effectScope } from 'vue'
import { configureHttpClient, invalidateSession } from './http-client.js'
import { useDrawArchive } from './use-draw-archive.js'
import { archiveCovers } from './archive-games.js'
import { archivePortrait } from './archive-art.js'
import { exampleProfile } from './draw-archive.js'
import ark from './archive-ark-art.json' with {type:'json'}
import rail from './archive-rail-art.json' with {type:'json'}

const role = {uid:'12345678',display_name:'博士',channel:'official'}
const connection = {...role,revision:'revision-1',source:'scan'}
const history = {uid:role.uid,list:Array.from({length:10},(_,pos)=>({
  pos,gachaTs:'1768000000001',category:'normal',poolName:'标准寻访',
  charName:pos===3?'能天使':'芬',rarity:pos===3?5:2,
}))}

function app(t,{game='arknights',cloud=false,connected=false}={}) {
  const calls=[], scope=effectScope()
  configureHttpClient({mode:cloud?'cloud':'local'})
  const tools={
    sources:()=>({sources:[{account_id:'end-a',role_id:'end-r',game_uid:'321',display_name:'测试管理员',channel:'official'}]}),
    start:()=>({attempt:'attempt-1',state:'waiting',qr:'data:image/png;base64,iVBORw0KGgo='}),
    roles:()=>({attempt:'attempt-1',state:'roles',roles:[role]}),
    bind:()=>{ connected=true;return {connection} },
    refresh:()=>({history}),forget:()=>{connected=false;return {ok:true}},
    preview:()=>({added:10,duplicates:0,conflicts:0,preview_id:'ticket'}),
    import:body=>{tools.saved=body;return {added:10,duplicates:0}},
  }
  t.mock.method(globalThis,'fetch',async(url,options)=>{
    const path=url.split('/').at(-1), body=options.body ? JSON.parse(options.body) : {}
    if (path==='csrf') return Response.json({csrf_token:'csrf'})
    if (cloud) {
      assert.equal(options.headers['X-Archive-User'],'alice')
      if (options.body) assert.equal(options.headers['X-CSRF-Token'],'csrf')
    }
    calls.push([path,body])
    if (path==='profiles') return Response.json({
      profiles:tools.saved?[{uid:role.uid}]:[],passport:{reuse:!cloud,connection:connected?connection:null},
    })
    if (path===role.uid) return Response.json(tools.saved)
    const action=body.action || path
    const result=await (tools[action] || (['poll','reuse','endfield'].includes(action)?tools.roles:()=>({})))(body,options.signal)
    return result instanceof Response ? result : Response.json(result)
  })
  const vm=scope.run(()=>useDrawArchive(game,{owner:'alice'}))
  t.after(()=>{scope.stop();configureHttpClient()})
  return {vm,calls,tools,scope}
}

for (const cloud of [false,true]) test((cloud?'cloud':'local')+' role choice syncs once, deduplicates on refresh and keeps records on disconnect',async t=>{
  const {vm,calls,tools}=app(t,{cloud})
  await vm.reload()
  const pass=vm.passport
  assert.equal(pass.state.reuse,!cloud)
  pass.open()
  if (cloud) {
    await pass.begin(true)
    assert.equal(calls.length,1)
    await pass.sources()
    const item=pass.state.sources[0]
    assert.equal(item.game_uid,'321')
    await pass.useSource({...item,role_id:'wrong'})
    assert.equal(pass.state.stage,'sources')
    await pass.useSource(item)
    assert.deepEqual(calls[2][1],{action:'endfield',account_id:'end-a',role_id:'end-r'})
    assert.equal(pass.state.sources.length,0)
  } else await pass.begin(true)
  assert.equal(pass.state.stage,'roles')
  await pass.bind({...role,uid:'1111'})
  assert.equal(calls.some(([,b])=>b.action==='bind'),false)
  await pass.bind(pass.state.roles[0])
  assert.equal(vm.error,'')
  assert.equal(vm.profile.uid,role.uid)
  assert.equal(vm.stats.high,1)
  assert.equal(vm.stats.total,10)
  assert.equal(vm.profile.records[3].name,'能天使')
  assert.deepEqual(calls.slice(cloud?2:1,cloud?7:6).map(([p,b])=>b.action||p),[cloud?'endfield':'reuse','bind','refresh','preview','import'])
  assert.equal(pass.state.attempt,'')
  assert.deepEqual(calls.find(([p])=>p==='preview')[1].records,vm.profile.records)
  assert.doesNotMatch(JSON.stringify(tools.saved),/revision-1|attempt-1|display_name|credentials|authkey|passport/)
  tools.preview=()=>({added:0,conflicts:0,duplicates:10,preview_id:'other'})
  await pass.refresh()
  assert.match(vm.note,/最新.*10/)
  assert.equal(calls.filter(([p])=>p==='import').length,1)
  await pass.forget()
  assert.equal(pass.state.saved,null)
  assert.equal(vm.stats.total,10)
})

for (const cloud of [true, false]) test((cloud ? 'cloud' : 'local') + ' switching tabs while role binding completes does not cancel the first sync', async t => {
  const { vm, tools, calls } = app(t, { cloud })
  const pass = vm.passport
  await vm.reload()
  pass.open()
  if (cloud) { await pass.sources(); await pass.useSource(pass.state.sources[0]) }
  else await pass.begin(true)
  const save = tools.bind
  let finish, started
  const pending = new Promise(resolve => { started = resolve })
  tools.bind = () => new Promise(resolve => {
    const response = save()
    finish = () => resolve(response)
    started()
  })
  const result = pass.bind(pass.state.roles[0])
  await pending
  vm.select('records')
  vm.select('gacha')
  finish()
  await result
  assert.equal(pass.state.saved?.uid, role.uid)
  assert.equal(vm.profile?.uid, role.uid)
  assert.equal(pass.state.open, false)
  assert.equal(calls.some(([, b]) => b.action === 'cancel'), false)
  assert.equal(calls.filter(([, b]) => b.action === 'refresh').length, 1)
  assert.equal(calls.filter(([path]) => path === 'import').length, 1)
})

test('a lost bind response rechecks the saved role but never imports from an unacknowledged selection', async t => {
  const { vm, tools, calls } = app(t, { cloud: true })
  const pass = vm.passport
  await vm.reload()
  pass.open()
  await pass.sources()
  await pass.useSource(pass.state.sources[0])
  tools.bind = () => { throw Error('响应中断') }
  tools.status = () => ({ connection, reuse: false })
  await pass.bind(pass.state.roles[0])
  assert.equal(pass.state.saved?.uid, role.uid)
  assert.equal(pass.state.open, false)
  assert.ok(vm.error)
  assert.equal(calls.at(-1)[1].action, 'status')
  assert.equal(calls.some(([, b]) => b.action === 'refresh'), false)
})

test('late or invalid session cannot resurrect a QR or merge a different UID',async t=>{
  const {vm,calls,tools}=app(t,{connected:true})
  await vm.reload()
  tools.refresh=()=>({history:{...history,uid:'777'}})
  await vm.passport.refresh()
  assert.match(vm.error,/角色/)
  assert.equal(calls.some(([p])=>p==='preview'),false)
  vm.passport.open()
  await vm.passport.begin()
  assert.match(vm.passport.state.qr,/^data:image\/png/)
  invalidateSession()
  assert.equal(vm.passport.state.saved,null)
  assert.equal(vm.passport.state.qr,'')
  assert.equal(vm.passport.state.attempt,'')
  await vm.passport.refresh()
  assert.equal(calls.filter(([,b])=>b.action==='refresh').length,1)
})

test('expired QR and user cancellation drop the attempt without changing the saved role',async t=>{
  const {vm,calls}=app(t,{connected:true})
  await vm.reload()
  vm.passport.open()
  await vm.passport.begin()
  vm.passport.close()
  assert.equal(vm.passport.state.qr,'')
  assert.equal(vm.passport.state.saved.uid,role.uid)
  assert.ok(calls.some(([,b])=>b.action==='cancel' && b.attempt==='attempt-1'))
})

async function scanning(t,options) {
  t.mock.timers.enable({apis:['setTimeout']})
  const ctx=app(t,options)
  const {vm,calls}=ctx
  await vm.reload()
  vm.passport.open()
  await vm.passport.begin()
  assert.equal(vm.passport.state.stage,'waiting')
  const flush=async()=>{ for (let i=0;i<20;i++) await new Promise(setImmediate) }
  const next=async()=>{ t.mock.timers.tick(2500); await flush() }
  const count=action=>calls.filter(([,b])=>b.action===action).length
  return {...ctx,next,flush,count}
}

test('a draft typed while the QR is open closes it on the server without an error',async t=>{
  const {vm,next,count}=await scanning(t)
  vm.manual='2026-01-01 08:00:00 6 能天使'
  await next()
  assert.equal(vm.error,'')
  assert.equal(vm.passport.state.open,false)
  assert.deepEqual([count('poll'),count('cancel')],[0,1])
  assert.match(vm.manual,/能天使/)
})

test('a draft typed while a poll is in flight is not interrupted by the role choice',async t=>{
  const {vm,tools,next,flush,count}=await scanning(t)
  let finish
  tools.poll=()=>new Promise(resolve=>{finish=()=>resolve(tools.roles())})
  await next()
  vm.manual='2026-01-01 08:00:00 6 能天使'
  finish()
  await flush()
  assert.equal(vm.passport.state.open,false)
  assert.equal(vm.passport.state.roles.length,0)
  assert.equal(count('cancel'),1)
  assert.equal(vm.error,'')
})

test('polling waits for another operation, and a poll that fails during one is still reported',async t=>{
  const {vm,tools,next,flush,count}=await scanning(t)
  vm.busy='正在读取档案'
  await next()
  assert.equal(count('poll'),0)
  assert.equal(vm.passport.state.open,true)
  vm.busy=''
  let finish
  tools.poll=()=>new Promise(resolve=>{finish=()=>resolve(Response.json({detail:'本次登录已结束，请重新扫码'},{status:409}))})
  await next()
  vm.busy='正在读取档案'
  finish()
  await flush()
  assert.match(vm.error,/重新扫码/)
  assert.equal(vm.passport.state.stage,'choose')
  assert.equal(vm.busy,'正在读取档案')
  vm.busy=''
})

for (const action of ['choose','remove']) test(action+' closes an open QR before the profile changes',async t=>{
  const {vm,tools,count}=await scanning(t)
  const saved={uid:role.uid,revision:'r',timezone:8,records:[],plan:null}
  tools.saved=saved
  vm.profiles=[{uid:role.uid}]
  vm.profile=saved
  await vm[action](role.uid)
  assert.equal(vm.error,'')
  assert.equal(vm.passport.state.open,false)
  assert.equal(count('cancel'),1)
})

test('conflicting rows stop direct refresh and keep a reviewable preview',async t=>{
  const {vm,calls,tools}=app(t,{connected:true})
  tools.preview=()=>({added:9,conflicts:1,duplicates:0,conflict_rows:[1],preview_id:'ticket'})
  await vm.reload()
  vm.mode='manual'
  await vm.passport.refresh()
  assert.equal(vm.mode,'file')
  assert.equal(vm.tab,'import')
  assert.equal(vm.preview.conflicts,1)
  assert.equal(vm.skipCount,10)
  await vm.confirmImport()
  assert.ok(!calls.some(([p])=>p==='import'))
})

test('a budget tried before the first scan can be saved after connecting',async t=>{
  const {vm}=app(t)
  await vm.reload()
  vm.plan.currency=12000
  vm.passport.open()
  await vm.passport.begin(true)
  await vm.passport.bind(vm.passport.state.roles[0])
  assert.equal(vm.profile.uid,role.uid)
  assert.equal(vm.plan.currency,12000)
  assert.match(vm.note,/已保留规划草稿/)
})

test('busy drafts, banners and demos are not silently overwritten',async t=>{
  const {vm,calls}=app(t,{connected:true})
  await vm.reload()
  vm.manual='未保存的记录'
  await vm.passport.refresh()
  assert.match(vm.error,/未完成/)
  assert.equal(vm.manual,'未保存的记录')
  vm.resetInput();vm.showDemo()
  await vm.passport.refresh()
  assert.equal(calls.length,1)
})

test('server expiry clears the stale badge without signing out of the website',async t=>{
  const {vm,tools}=app(t,{connected:true,cloud:true})
  tools.refresh=()=>Response.json({detail:'授权过期，请重试'},{status:409})
  tools.status=()=>({connection:null,reuse:false})
  await vm.reload()
  await vm.passport.refresh()
  assert.match(vm.error,/过期/)
  assert.equal(vm.passport.state.saved,null)
  vm.passport.open()
  assert.equal(vm.passport.state.stage,'choose')
})

test('official rail summary is a separate view and never reaches archive writes',async t=>{
  const {vm,calls,tools}=app(t,{game:'star_rail'})
  const regions={cn:{bound:true,uid:'100001111',saved:true},os:{bound:false,uid:'',saved:false}}
  tools.status=()=>({available:true,regions})
  tools.refresh=()=>({region:'cn',available:true,regions,summary:{uid:'100001111',recent:[],pools:[{label:'角色活动跃迁',pity:0,records:[]}]}})
  await vm.reload(); await vm.official('status','cn'); await vm.official('refresh','cn')
  assert.equal(vm.officialStats.pools[0].pity,0)
  assert.equal(vm.profile,null)
  assert.deepEqual(calls.at(-1)[1],{action:'refresh',region:'cn',expected_uid:'100001111'})
  tools.refresh=()=>({region:'cn',available:true,regions,summary:{uid:'111111112'}})
  await vm.official('refresh','cn')
  assert.match(vm.error,/不一致/)
  assert.equal(vm.officialStats,null)
  assert.ok(calls.every(([p])=>['portal','profiles'].includes(p)))
})

for (const [change,replacement] of [
  ['replaced',{bound:true,saved:true,uid:'100002222'}],
  ['forgotten',{bound:false,saved:false,uid:''}],
  ['unbound',{bound:false,saved:true,uid:'100001111'}],
]) test('portal status clears a summary when another tab has '+change+' the role',async t=>{
  const {vm,calls,tools}=app(t,{game:'star_rail'})
  const initial={bound:true,saved:true,uid:'100001111'}
  let cn=initial
  tools.status=()=>({available:true,regions:{cn,os:{bound:false,saved:false,uid:''}}})
  tools.login=()=>({...tools.status(),region:'cn',summary:{uid:initial.uid,recent:[],pools:[]}})
  await vm.official('login','cn')
  await vm.official('status','cn')
  assert.equal(vm.officialStats.uid,initial.uid)
  cn=replacement
  await vm.official('status','cn')
  assert.deepEqual(vm.portal.regions.cn,replacement)
  assert.equal(vm.officialStats,null)
  cn=initial
  await vm.official('status','cn')
  assert.equal(vm.officialStats,null,'restoring an ID must not restore outdated statistics')
  assert.deepEqual(calls.map(([,body])=>body.action),['login','status','status','status'])
})

test('portal is never available via cloud, preview or other games',async t=>{
  const {vm,calls}=app(t,{game:'star_rail',cloud:true})
  for (const action of ['login','refresh','forget','status']) await vm.official(action,'cn')
  assert.equal(calls.length,0)
  vm.passport.open()
  assert.equal(vm.passport.state.open,false)
})

test('publisher-only covers and portraits, exact lookup, alternate units and dotted names',()=>{
  assert.match(archiveCovers.arknights,/^https:\/\/web\.hycdn\.cn\//)
  assert.match(archiveCovers.star_rail,/^https:\/\/upload-os-bbs\.hoyolab\.com\//)
  assert.ok(Object.keys(ark.avatars).length>=400 && Object.keys(rail.avatars).length>=260)
  for (const [game,items,host] of [['arknights',ark,'web.hycdn.cn'],['star_rail',rail,'act-upload.mihoyo.com']]) {
    for (const url of Object.values(items.avatars)) {
      const link=new URL(url)
      assert.equal(link.origin,'https://'+host)
      assert.equal(link.search,'')
    }
    for (const row of exampleProfile(game).records) assert.ok(archivePortrait(game,row),row.name)
    for (const name of ['constructor','__proto__','https://example.com/a','未知干员']) assert.equal(archivePortrait(game,{name}),'')
  }
  assert.equal(archivePortrait('arknights',{itemId:'char_103_angel',name:'Exusiai'}),ark.avatars['能天使'])
  assert.equal(archivePortrait('arknights',{itemId:'char_103_angel',name:'银灰'}),'')
  assert.equal(archivePortrait('star_rail',{name:'阮·梅'}),rail.avatars['阮•梅'])
  assert.notEqual(ark.avatars['德克萨斯'],ark.avatars['缄默德克萨斯'])
})
