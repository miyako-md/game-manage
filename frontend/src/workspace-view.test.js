import test from 'node:test'
import assert from 'node:assert/strict'
import { saveView, readView, dateGroups } from './workspace-view.js'

test('resume keeps game sections per site user, and restricted storage is optional', t => {
  const data = new Map()
  Object.defineProperty(globalThis,'localStorage',{configurable:true,value:{getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v)}})
  t.after(()=>delete globalThis.localStorage)
  saveView('a','nte','characters')
  saveView('a','endfield','ship')
  assert.equal(readView('a','last'),'endfield')
  assert.equal(readView('a','nte'),'characters')
  assert.equal(readView('b','nte'),null)
  assert.equal(readView('','nte'),null)
  saveView('a','calendar',{category:'限时活动',list:true})
  assert.equal(readView('a','last'),'endfield')
  saveView('','arknights','records')
  assert.equal(readView('','last'),'arknights')
  saveView('','star_rail','plan')
  assert.equal(readView('','last'),'star_rail')
  assert.equal(readView('','arknights'),'records')
  assert.equal(readView('a','last'),'endfield')
  data.forEach((_,k)=>data.set(k,'{'))
  assert.equal(readView('a','calendar'),null)
  delete globalThis.localStorage
  assert.doesNotThrow(()=>saveView('','nte','overview'))
})

test('list groups next boundaries by local day without inventing conditional deadlines', () => {
  const now = new Date(2026,11,19,11).getTime()
  const day = 86400000
  const event = (name,start,end,status='进行中')=>({name,status,geometry:{start,end}})
  const rows=[event('结束',now-day,now-1,'已结束'),event('未定',now-day,null),event('即将开始',now+day,now+2*day,'未开始'),event('今天',now-day,now+60000),event('全天',now-day, new Date(2026,11,20).getTime())]
  rows[4].end_date='2026-12-19'
  const groups=dateGroups(rows,now)
  assert.deepEqual(groups.map(g=>g.title),['2026-12-19','2026-12-20','截止待确认','已结束'])
  assert.equal(groups[1].items[0].side,'start')
  assert.equal(groups[0].items.length,2)
  assert.equal(rows[0].name,'结束')
})
