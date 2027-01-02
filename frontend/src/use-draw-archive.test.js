import { test } from 'node:test'
import assert from 'node:assert/strict'
import { resolveObjectURL } from 'node:buffer'
import { effectScope } from 'vue'
import { useDrawArchive } from './use-draw-archive.js'
import { configureHttpClient, invalidateSession } from './http-client.js'

const doc = { info:{version:'v4.2'}, hk4e:[{cookie:'other-game'}], hkrpg:['2000','3000'].map(uid=>({uid,timezone:8,list:[
  {id:'9007199254740993001',uid,gacha_type:'11',name:'希儿',time:'2026-01-25 12:00:00',rank_type:'5',private:'filtered'}
]}))}
function setup(t,cloud=false) {
  configureHttpClient({mode:cloud?'cloud':'local'})
  const calls=[], scope=effectScope()
  t.after(()=>{scope.stop(); configureHttpClient()})
  t.mock.method(globalThis,'fetch',async(path,opts)=>{
    calls.push([path,opts])
    const last=path.split('/').at(-1)
    return Response.json(({profiles:{profiles:[]},csrf:{csrf_token:'csrf-ok'}, preview:{added:1,duplicates:0,conflicts:0,preview_id:'id'},import:{added:1}})[last] || {})
  })
  const vm=scope.run(()=>useDrawArchive('star_rail',{owner:cloud?'user-a':''}))
  return {vm,calls}
}
test('preview selects one UID and transmits no other games, then invalidates stale confirmation',async t=>{
  const {vm,calls}=setup(t,true)
  await vm.reload()
  await vm.openFile(new File([JSON.stringify(doc)],'test.json'))
  assert.deepEqual(vm.choices,['2000','3000'])
  assert.equal(calls.length,1)
  assert.equal(calls[0][1].headers['X-Archive-User'],'user-a')
  vm.uid='3000'
  await vm.previewFile()
  assert.equal(vm.preview.added,1)
  assert.equal(calls.at(-1)[1].headers['X-CSRF-Token'],'csrf-ok')
  assert.equal(calls.at(-1)[1].headers['X-Archive-User'],'user-a')
  assert.doesNotMatch(calls.at(-1)[1].body,/2000|other-game|filtered/)
  vm.uid='2000'
  assert.equal(vm.preview,null)
  await vm.confirmImport()
  assert.equal(calls.filter(([url])=>url.endsWith('/import')).length,0)
})
test('reloading during an unfinished import preserves the unsaved budget, input and preview', async t => {
  const { vm, calls } = setup(t, true)
  await vm.reload()
  vm.plan.goal = 155
  vm.manual = '2026-01-02 19:00:05 5 希儿'
  await vm.reload()
  assert.equal(vm.plan.goal, 155)
  assert.match(vm.manual, /希儿/)
  vm.manual = ''
  vm.plan.goal = 90
  await vm.openFile(new File([JSON.stringify(doc)],'test.json'))
  vm.uid = '3000'
  await vm.previewFile()
  const original = vm.preview
  await vm.reload()
  assert.ok(original)
  assert.equal(vm.preview, original)
  assert.equal(calls.filter(([path]) => path.endsWith('/profiles')).length, 3)
  assert.equal(calls.filter(([path]) => path.endsWith('/import')).length, 0)
})

test('demo never persists and cloud cannot submit a link',async t=>{
  const {vm,calls}=setup(t,true)
  vm.showDemo()
  assert.ok(vm.stats.total)
  await vm.savePlan()
  await vm.readLink()
  assert.equal(calls.length,0)
  invalidateSession()
  assert.equal(vm.profile,null)
})
test('cloud downloads keep compact backup and UIGF names without exporting private profile metadata', async t => {
  const { vm, calls } = setup(t, true)
  const previous = globalThis.document, saved = []
  t.after(() => { globalThis.document = previous })
  t.mock.timers.enable({ apis: ['setTimeout'] })
  globalThis.document = { createElement: () => ({ click() { saved.push(this) } }) }
  vm.profile = { uid: '2000', timezone: 8, revision: 'private', records: [
    { id: '9007199254740993001', pool: '11', bannerId: '22', itemId: '33', name: '希儿', time: '2026-01-25 12:00:00', rank: 5 },
  ] }
  vm.download()
  vm.download(true)
  assert.equal(vm.error, '')
  assert.deepEqual(saved.map(a => a.download), ['star_rail-2000.json', 'UIGF-2000.json'])
  const [backup, uigf] = await Promise.all(saved.map(a => resolveObjectURL(a.href).text()))
  assert.doesNotMatch(backup + uigf, /private|\n/)
  assert.equal(JSON.parse(backup).format, 'game-manage-draw-archive')
  assert.equal(JSON.parse(uigf).hkrpg[0].list[0].id, '9007199254740993001')
  assert.equal(calls.length, 0)
  t.mock.timers.tick(2000)
})
test('link is cleared before requesting, errors are recoverable, bad JSON does not submit',async t=>{
  const {vm,calls}=setup(t)
  vm.link='https://example.invalid/?authkey=foo'
  await vm.readLink()
  assert.equal(vm.link,'')
  assert.equal(calls.length,1)
  await vm.openFile(new File(['{bad}'],'fail.json'))
  assert.match(vm.error,/JSON/)
  assert.equal(calls.length,1)
})
test('a successful temporary link reaches preview only and never sends the URL to the ledger',async t=>{
  const {vm,calls}=setup(t)
  const clean={uid:'2000',region_time_zone:8,list:doc.hkrpg[0].list}
  globalThis.fetch.mock.mockImplementationOnce(async (path,opts)=>{
    calls.push([path,opts])
    return Response.json({retcode:0,data:clean})
  })
  vm.link='https://example.invalid/?authkey=private'
  await vm.readLink()
  assert.equal(vm.error,'')
  assert.equal(vm.preview.added,1)
  assert.equal(vm.link,'')
  assert.equal(calls[1][1].headers['X-Archive-User'],undefined)
  assert.doesNotMatch(calls[1][1].body,/authkey|private/)
})

test('a rejected stale tab clears imported records, linked handle and unsubmitted text',async t=>{
  const {vm}=setup(t,true)
  vm.profile={uid:'2000',records:[]}
  vm.manual='2026-01-25 12:00:00 5 银狼'
  vm.handle={name:'personal.json'}
  globalThis.fetch.mock.mockImplementationOnce(async()=>Response.json({detail:'archive_session_changed'},{status:401}))
  await vm.reload()
  assert.equal(vm.profile,null)
  assert.equal(vm.handle,null)
  assert.equal(vm.manual,'')
})

test('cloud preview refuses private material in whitelisted fields before any requests',async t=>{
  const {vm,calls}=setup(t,true)
  const bad=structuredClone(doc)
  bad.hkrpg[0].list[0].name='ａｕｔｈｋｅｙ＝fake'
  await vm.openFile(new File([JSON.stringify(bad)],'test.json'))
  assert.ok(vm.error)
  vm.uid='2000'
  vm.manual='2026-01-25 12:00:00 5 authorization: Bearer demo'
  await vm.previewRows()
  assert.ok(vm.error)
  vm.profile={uid:'2000',revision:'synthetic',records:[]}
  vm.plan.target='password＝demo'
  await vm.savePlan()
  assert.ok(vm.error)
  assert.equal(calls.length,0)
})

test('pasting an image only runs local recognition and pasting text stays native',async t=>{
  const {vm,calls}=setup(t,true)
  let consumed = 0
  const paste = files => vm.pasteScreenshots({clipboardData:{files},preventDefault(){consumed++}})
  await paste([])
  await paste([new File(['{}'],'other.json',{type:'application/json'})])
  assert.equal(consumed,0)
  vm.manual='现有补录内容'
  await paste([new File(['image'],'image.png',{type:'image/png'})])
  assert.equal(consumed,1)
  assert.ok(vm.error)
  assert.equal(vm.manual,'现有补录内容')
  assert.equal(calls.length,0)
})

test('opening a different file never carries over the last manual category',async t=>{
  const {vm}=setup(t)
  vm.category='normal'
  await vm.openFile(new File([JSON.stringify(doc)],'two.json'))
  assert.equal(vm.category,'')
})

test('a budget draft survives the first import but is not attached to another UID',async t=>{
  const {vm,calls}=setup(t)
  assert.equal(vm.planEdited,false)
  vm.plan.currency=1234
  assert.equal(vm.planEdited,true)
  let uid='2000'
  globalThis.fetch.mock.mockImplementation(async(path,opts)=>{
    calls.push([path,opts])
    if (path.endsWith('/profiles')) return Response.json({profiles:[{uid}]})
    if (path.endsWith('/'+uid)) return Response.json({uid,records:[],timezone:8})
    return Response.json({added:1,duplicates:0,conflicts:0,preview_id:'id'})
  })
  async function accept() {
    vm.uid=uid
    vm.manual='2026-01-25 12:00:00 5 银狼'
    await vm.previewRows()
    await vm.confirmImport()
    assert.equal(vm.profile.uid,uid)
  }
  await accept()
  assert.equal(vm.plan.currency,1234)
  assert.match(vm.note,/规划草稿/)
  uid='3000'
  await accept()
  assert.equal(vm.plan.currency,0)
  assert.equal(vm.planEdited,false)
  assert.equal(calls.filter(([path])=>path.endsWith('/plan')).length,0)
})

test('resolving a mixed preview excludes all draws at disputed seconds and previews again before writing',async t=>{
  const {vm,calls}=setup(t)
  vm.uid='2000'
  vm.manual=['2026-01-25 12:00:00 5 银狼','2026-01-25 12:00:00 4 丹恒','2026-01-26 00:00:00 4 三月七'].join('\n')
  globalThis.fetch.mock.mockImplementationOnce(async(path,opts)=>{
    calls.push([path,opts])
    return Response.json({added:2,conflicts:1,duplicates:0,conflict_rows:[2],preview_id:'before'})
  })
  await vm.previewRows()
  assert.deepEqual(vm.conflictTimes,['2026-01-25 12:00:00'])
  assert.equal(vm.skipCount,2)
  await vm.confirmImport()
  assert.equal(calls.length,1)
  await vm.skipConflicts()
  assert.equal(calls.length,2)
  assert.ok(calls.every(([path])=>path.endsWith('/preview')))
  assert.equal(vm.preview.doc.records.length,1)
  assert.equal(vm.preview.doc.records[0].name,'三月七')
  assert.match(vm.preview.warning,/跳过.*2 抽/)
  assert.equal(vm.preview.preview_id,'id')
})

test('a rejected CSRF token is dropped, so the next write fetches a new one',async t=>{
  const {vm,calls}=setup(t,true)
  let token='old'
  globalThis.fetch.mock.mockImplementation(async(path,opts)=>{
    calls.push([path,opts])
    if (path.endsWith('/csrf')) return Response.json({csrf_token:token})
    if (opts.headers['X-CSRF-Token']!==token) return Response.json({detail:'csrf_required'},{status:403})
    return Response.json({added:1,duplicates:0,conflicts:0,preview_id:'id'})
  })
  vm.uid='2000'; vm.manual='2026-01-25 12:00:00 5 希儿'
  await vm.previewRows()
  assert.equal(vm.error,'')
  token='new'
  await vm.previewRows()
  assert.match(vm.error,/请重试/)
  const posts=()=>calls.filter(([path])=>path.endsWith('/preview')).length
  assert.equal(posts(),2,'a rejected write is never repeated on its own')
  await vm.previewRows()
  assert.equal(vm.error,'')
  assert.equal(vm.preview.added,1)
  assert.equal(calls.filter(([path])=>path.endsWith('/csrf')).length,2)
})

test('saving a plan with spaces around the target leaves no unsaved edits, and keeps later typing',async t=>{
  const {vm,calls}=setup(t,true)
  const reply=()=>Response.json({ok:true,revision:'two'})
  const original=globalThis.fetch.mock.calls.length
  vm.profile={uid:'2000',revision:'one',records:[],plan:null}
  vm.plan.target='  黄泉 '
  assert.equal(vm.planEdited,true)
  await vm.savePlan()
  assert.equal(vm.error,'')
  assert.equal(JSON.parse(calls.at(-1)[1].body).plan.target,'黄泉')
  assert.equal(vm.plan.target,'黄泉')
  assert.equal(vm.planEdited,false)
  assert.equal(original,0)
  globalThis.fetch.mock.mockImplementationOnce(async()=>{ vm.plan.goal=120; return reply() })
  vm.plan.target='流萤 '
  await vm.savePlan()
  assert.equal(vm.plan.target,'流萤')
  assert.equal(vm.plan.goal,120)
  assert.equal(vm.planEdited,true)
})
