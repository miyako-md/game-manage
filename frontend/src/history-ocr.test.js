import test from 'node:test'
import assert from 'node:assert/strict'
import { parseCells } from './history-ocr.js'
import { changed } from './history-video.js'
import { mergePages } from './nte-screenshots.js'

const cell=(text,x,y=.5)=>({text,x,y,score:.92})
test('Wuwa split time columns preserve pool, name, type and stars; same-second rolls remain separate',()=>{
  const p=parseCells([cell('角色精准调谐',.3,.2),cell('武器',.22),cell('测试武器名',.38),cell('4星',.58),
    cell('2026-09-16',.72),cell('12:49:25',.84),cell('1/3',.5,.85)],'wuwa')
  assert.equal(p.pool,'1')
  assert.equal(p.rows[0].rank,'4')
  assert.equal(p.rows[0].timestamp,'2026-09-16 12:49:25')
  assert.equal(p.rows[0].name,'测试武器名')
  p.rows.push({...p.rows[0]})
  const {data,errors}=mergePages([p,p],'1','123:s')
  assert.deepEqual(errors,[])
  assert.deepEqual(data.info,{uid:'123',server_id:'s'})
  assert.equal(data.list.length,2)
  assert.notEqual(data.list[0].draw_id,data.list[1].draw_id)
  assert.ok(data.warnings.includes('SOURCE_PAGE_GAP'))
  p.rows[0].rank=''
  assert.ok(mergePages([p],'1','123:s').errors.length)
})
test('NTE browser parser distinguishes bonus from roll, unknown page stays unresolved',()=>{
  const p=parseCells([cell('标准棋盘',.5,.33),cell('集点赠礼',.2),cell('道具',.42),cell('2026-09-16 12:49:25',.77)],'nte')
  assert.equal(p.pool,'Lottery_Permanent')
  assert.equal(p.rows[0].kind,'points_gift')
  assert.equal(p.page,null)
  assert.ok(mergePages([p],p.pool).errors.length)
})
test('video sampling ignores minor noise and retains meaningful transitions',()=>{
  const a=new Uint8ClampedArray(120)
  assert.ok(changed(null,a))
  assert.ok(!changed(a,a.slice().fill(3)))
  assert.ok(changed(a,a.slice().fill(90)))
})
