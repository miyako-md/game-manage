import test from 'node:test'
import assert from 'node:assert/strict'
import { mergePages, validTime } from './nte-screenshots.js'

const pool = 'Lottery_LimitedCharacter'
const row = { timestamp:'2026-05-01 11:10:09', name:'同名道具', kind:'dice', roll:1, quantity:1, confidence:.96 }
const page = (number, rows=[row]) => ({ page:number, total:3, pool, rows })
test('out of order duplicate pages merge once, preserve identical rolls, flag gap and retain stable identities',()=>{
  const newer = page(1,[row,row])
  const older = page(3,[{...row,timestamp:'2026-04-01 00:00:00'}])
  const { data, notes, errors } = mergePages([older,newer,newer],pool)
  assert.deepEqual(errors,[])
  assert.match(notes.join(' '), /缺页 2/)
  assert.match(notes.join(' '), /重复/)
  assert.deepEqual(data.scan.pages_seen,[1,3])
  assert.deepEqual(data.records.map(r=>r.timestamp_group_ordinal),[0,1,0])
  assert.equal(new Set(data.records.map(r=>r.uid)).size,3)
  assert.deepEqual(mergePages([newer,older],pool).data,data)
})
test('low confidence, invalid dates, pool mismatch and conflicting pages require review',()=>{
  for (const changes of [{confidence:.2},{timestamp:'2026-02-30 04:05:06'},{kind:''},{name:''},{quantity:-1}])
    assert.ok(mergePages([page(1,[{...row,...changes}])],pool).errors.length)
  assert.equal(mergePages([page(1,[{...row,confidence:.1,checked:true}])],pool).errors.length,0)
  assert.ok(mergePages([page(1)],'Lottery_Permanent').errors.length)
  assert.ok(mergePages([page(1),page(1,[{...row,name:'其他'}])],pool).errors.length)
  assert.ok(mergePages([page(0)],pool).errors.length)
  assert.ok(!validTime('2026-10-01 24:00:00'))
})
test('overlap is surfaced without removing valid same-second rewards and partial history never claims continuity',()=>{
  const newer=page(1,[{...row,name:'第一条'},row])
  const older=page(2,[row,{...row,timestamp:'2026-05-01 11:10:08'}])
  const {notes,data}=mergePages([newer,older],pool)
  assert.match(notes.join(' '), /同秒/)
  assert.ok(data.scan.warnings.includes('SCREENSHOT_OCR'))
  assert.equal(data.records.length,4)
  older.rows[0]={...row,ignore:true}
  assert.equal(mergePages([newer,older],pool).data.records.length,3)
})
