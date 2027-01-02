import test from 'node:test'
import assert from 'node:assert/strict'
import { archiveStats, budget, previewManual, parseArchive, archiveBackup, exampleProfile, ruleNote, verifiedCap, appendScreenshot } from './draw-archive.js'
import { archivePortrait } from './archive-art.js'

const pulls = (ranks,pool='11') => ranks.map((rank,i) => ({pool,rank,id:String(i+1),name:'记录'+i,banner:'活动',
  order:0,time:'2026-01-01 00:00:'+String(i).padStart(2,'0')}))

test('observed intervals exclude first high and missing rarities, track pool carry across banners', () => {
  const records = pulls([4,5,3,4,5,3,null,5,4,5,4])
  records[4].banner='另一期'
  const stats = archiveStats('star_rail', [...records, ...pulls([5,4],'21')])
  assert.equal(stats.total,13)
  assert.equal(stats.high,5)
  const [role,collab]=stats.pools
  assert.deepEqual(role.events.map(r=>r.interval),[2,null,3,null])
  assert.deepEqual([role.average,role.min,role.max,role.pity,role.unknown],[2.5,2,3,1,1])
  assert.equal(collab.pity,1)
  assert.match(ruleNote('star_rail',role,true),/89/)
  assert.match(ruleNote('star_rail',collab,true),/联动.*90.*89/)
  assert.match(ruleNote('star_rail',{...collab,id:'22'},true),/联动.*80.*79/)
  assert.doesNotMatch(ruleNote('star_rail',role,false),/89/)
  assert.equal(archiveStats('star_rail',pulls([5,4,null,4])).pools[0].pity,null)
  assert.equal(archiveStats('star_rail',pulls([4,3])).pools[0].pity,null)
  assert.equal(archiveStats('star_rail',pulls([5])).pools[0].pity,0)
})
test('newcomer, limited and unknown rules do not invent recurring hard pity', () => {
  assert.doesNotMatch(ruleNote('star_rail',archiveStats('star_rail',pulls([5,3],'2')).pools[0],true),/49/)
  assert.doesNotMatch(ruleNote('arknights',archiveStats('arknights',pulls([6,3],'other:1')).pools[0],true),/49/)
  assert.match(ruleNote('star_rail',archiveStats('star_rail',pulls([5,4,4],'12')).pools[0],true),/78/)
})
test('only a verified ordinary round has a meter denominator, including an exact zero', () => {
  for (const [id, cap] of [['11', 90], ['1', 90], ['12', 80]]) {
    for (const pity of [0, cap - 1]) {
      assert.equal(verifiedCap('star_rail', { id, pity }, true), cap)
      assert.equal(verifiedCap('star_rail', { id, pity }, false), null)
    }
    for (const pity of [cap, cap + 1, null, -1, 5.5])
      assert.equal(verifiedCap('star_rail', { id, pity }, true), null)
  }
  for (const id of ['2', '21', '22', 'unknown']) assert.equal(verifiedCap('star_rail', { id, pity: 38 }, true), null)
  assert.equal(verifiedCap('arknights', { id: 'normal', pity: 48 }, true), null)
})
test('plan does not add monthly income to current pulls or mix ordinary rail passes',()=>{
  const plan={goal:90,currency:321,tickets:5,extra:9,income:160}
  assert.deepEqual(budget('star_rail',plan), {available:7,future:8,gap:82,missing:13119})
  assert.deepEqual(budget('arknights',{...plan,currency:1200,extra:1,income:600}), {available:17,future:18,gap:72,missing:43200})
  assert.equal(budget('star_rail',{...plan,currency:-1}), null)
})
test('manual rows have stable ids and preserve duplicates within a ten-pull',()=>{
  const input = '2026-01-02 15:04:05 4 丹恒'
  const r = previewManual('star_rail','123','11',input+'\n'+input,8)
  assert.equal(r.records.length,2)
  assert.notEqual(r.records[0].id,r.records[1].id)
  assert.equal(r.records[1].order,1)
  assert.throws(()=>previewManual('star_rail','123','11',input+'\n2026-02-30 00:00:00 5 希儿',8))
  assert.throws(()=>previewManual('star_rail','123','11',input.replace('4 丹恒','? 丹恒'),8))
  assert.throws(()=>previewManual('arknights','123','normal',input.replace('丹恒','https://example.invalid'),8))
})
test('backup roundtrips selected profile only, refuses unknown fields, UID mismatch and wrong games',()=>{
  const p=exampleProfile('arknights')
  const doc=archiveBackup('arknights',p)
  assert.deepEqual(parseArchive('arknights',doc,p.uid).records, p.records)
  assert.throws(()=>parseArchive('star_rail',doc,p.uid))
  assert.throws(()=>parseArchive('arknights',doc,'1234'))
  doc.records[0].cookie='private'
  assert.throws(()=>parseArchive('arknights',doc,p.uid))
})
test('synthetic data has distinct ids, correct rarity ceilings and multiple pools',()=>{
  for (const game of ['arknights','star_rail']) {
    const profile=exampleProfile(game)
    const stats=archiveStats(game,profile.records)
    assert.equal(new Set(profile.records.map(r=>r.id)).size, stats.total)
    assert.ok(stats.pools.length>=3 && stats.high>=5)
    assert.ok(stats.pools.every(p=>p.total>0))
  }
})

test('manual input accepts ten identical pulls and rejects the same ten twice', () => {
  const ten = Array(10).fill('2026-01-02 15:04:05 3 轮契').join('\n')
  assert.equal(previewManual('star_rail','123','11',ten,8).records.length,10)
  assert.throws(()=>previewManual('star_rail','123','11',ten+'\n'+ten,8),/10 抽/)
})

test('separate screenshot batches with a shared timestamp require one ordered batch',()=>{
  const first='2026-01-25 09:00:00 5 银狼'
  const second='2026-01-25 09:00:00 4 丹恒'
  const older='2026-01-20 08:02:05 4 三月七'
  assert.throws(()=>appendScreenshot(first,second),/同一秒/)
  assert.throws(()=>appendScreenshot(first,first),/重复/)
  assert.equal(appendScreenshot(second+'\n'+first,older),[older,second,first].join('\n'))
  assert.equal(appendScreenshot('',second+'\n'+first),[second,first].join('\n'))
})

test('private text is rejected in manual fields and backup rows before presentation', () => {
  for (const value of ['hTTps://example.invalid','authkey＝demo','password=demo','Authorization: Bearer test','ＴＯＫＥＮ：Ａ','demo\u200b']) {
    const doc = archiveBackup('star_rail',exampleProfile('star_rail'))
    doc.records[0].kind=value
    assert.throws(()=>parseArchive('star_rail',doc))
    assert.throws(()=>previewManual('arknights','123','other','2026-01-02 15:04:05 4 砾',8,value))
    assert.throws(()=>previewManual('arknights','123','normal','2026-01-02 15:04:05 4 '+value,8))
  }
})

test('a temporary banner name is replaced once newer records carry the real one',()=>{
  const row=(banner,i,pool='other:x')=>({id:String(i),pool,banner,name:'芬',rank:3,order:0,time:'2026-01-01 00:00:0'+i})
  const label=rows=>archiveStats('arknights',rows).pools[0].label
  assert.equal(label([row('未知寻访',1),row('雪落心湖',2)]),'雪落心湖')
  assert.equal(label([row('雪落心湖',1),row('未知寻访',2)]),'雪落心湖')
  assert.equal(label([row('未知寻访',1,'normal'),row('某期',2,'normal')]),'标准寻访')
})
test('manual rows accept a pasted UID with surrounding spaces',()=>{
  const row='2026-01-01 00:00:00 5 希儿'
  assert.equal(previewManual('star_rail',' 100000001\n','11',row,8).uid,'100000001')
  assert.throws(()=>previewManual('star_rail','1000 0001','11',row,8),/UID/)
})
test('the demo uses official names, so its portraits resolve',()=>{
  const names=new Set(exampleProfile('star_rail').records.map(r=>r.name))
  assert.ok(names.has('阮•梅') && archivePortrait('star_rail',{name:'阮•梅'}))
})
