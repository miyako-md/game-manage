import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { previewFileData, readProfile } from '../preview/read-file.js'
import { archiveBackup, archiveStats, newPlan } from './draw-archive.js'

const example = name => JSON.parse(readFileSync(new URL('../../examples/draw-archive/'+name+'.json',import.meta.url)))
const file = data => new File(['\ufeff'+JSON.stringify(data)],'history.json')

test('offline reader shows only the chosen rail UID and the same chronological order as the archive',async()=>{
  const doc=example('star_rail')
  doc.hkrpg[0].list.reverse()
  doc.hkrpg[0].list[0].unrelated='hidden'
  const {ids,data}=await previewFileData('star_rail',file(doc))
  assert.deepEqual(ids,['100000002','100000003'])
  assert.throws(()=>readProfile('star_rail',data,''),/UID/)
  const profile=readProfile('star_rail',data,ids[0])
  assert.equal(profile.records.length,6)
  assert.equal(profile.records[0].id,'9007199254740993001')
  assert.equal(archiveStats('star_rail',profile.records).pools[0].pity,1)
  assert.doesNotMatch(JSON.stringify(profile),/hidden|100000003/)
})

test('offline reader keeps duplicate operators and budgets but never guesses a missing UID',async()=>{
  const doc=example('arknights')
  delete doc.uid
  const {ids,data}=await previewFileData('arknights',file(doc))
  assert.deepEqual(ids,[])
  assert.throws(()=>readProfile('arknights',data,''),/UID/)
  const profile=readProfile('arknights',data,'721')
  assert.equal(profile.records.length,10)
  assert.equal(archiveStats('arknights',profile.records).pools[0].pity,4)
  const saved=archiveBackup('arknights',{...profile,plan:{...newPlan('arknights'),target:'下一位干员'}})
  assert.equal(readProfile('arknights',saved,'721').plan.target,'下一位干员')
})

test('ambiguous or malformed files cannot replace an offline trial',async()=>{
  const rail=example('star_rail'), uid=rail.hkrpg[0].uid
  const saved=archiveBackup('star_rail',readProfile('star_rail',rail,uid))
  for (const patch of [{time:'2026-02-30 00:00:00'},{pool:'constructor'},{rank:6},{id:33},{order:-1},{name:null}]) {
    const records=[{...saved.records[0],...patch}]
    assert.throws(()=>readProfile('star_rail',{...saved,records},uid))
  }
  rail.hkrpg[0].list.push({...rail.hkrpg[0].list[0]})
  assert.throws(()=>readProfile('star_rail',rail,uid),/重复/)
  await assert.rejects(previewFileData('arknights',new File(['bad'],'broken.json')),/JSON/)
  await assert.rejects(previewFileData('star_rail',{size:8388609,name:'large.json'}),/8 MiB/)
})

test('offline reader accepts a millisecond export whose first draw falls on a whole second',async()=>{
  const draw={poolName:'标准寻访',category:'normal',charName:'芬',rarity:2,pos:0}
  const file={uid:'123',list:[{...draw,gachaTs:'1767225600345'},{...draw,gachaTs:'1767225600000'}]}
  assert.deepEqual(readProfile('arknights',file,'123').records.map(r=>r.order),[0,345000])
})
