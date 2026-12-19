import test from 'node:test'
import assert from 'node:assert/strict'
import { cycle, customTasks, reorder, ordered, loadPreferences, savePreferences, expiredAccess, refillAt } from './overview-planner.js'

const now = Date.parse('2026-12-21T03:59:00+08:00')
test('custom checkmarks reset daily or on Monday at 04:00 Beijing time', () => {
  for (const daily of [true, false]) {
    const task = { id: 'x', name: '材料', daily, checked: cycle(now, daily) }
    assert.equal(customTasks([task], now)[0].done, true)
    assert.equal(customTasks([task], now + 60000)[0].done, false)
    assert.equal(customTasks([task], now - 86400000)[0].done, !daily)
  }
})
test('orders preserve new games and do not mutate input', () => {
  const games = ['a','b','c'].map(game_id => ({game_id}))
  assert.deepEqual(ordered(games, ['b','old']).map(g=>g.game_id), ['b','a','c'])
  assert.deepEqual(reorder(games, 1, -1), ['b','a','c'])
  assert.deepEqual(reorder(games, 0, -1), ['a','b','c'])
})
test('storage isolates accounts, discards malformed entries and handles denial', () => {
  const data = new Map()
  const storage = {getItem:key=>data.get(key), setItem:(k,v)=>data.set(k,v)}
  const prefs = {order:['nte'], hidden:['hero'], tasks:[null, {id:'1',name:'abc',daily:false}]}
  assert.equal(savePreferences('a',prefs,storage), true)
  assert.deepEqual(loadPreferences('b',storage).tasks, [])
  assert.equal(loadPreferences('a',storage).tasks.length,1)
  assert.equal(savePreferences('a',prefs,{}),false)
  assert.deepEqual(loadPreferences('a',{}).order,[])
})
test('only private authorization failures pause personal status; no speculative refill times', () => {
  const expired = {poll_status:{state:'auth_expired'}}
  assert.equal(expiredAccess({}, { events:expired }),false)
  assert.equal(expiredAccess({}, { account:expired }),true)
  const s = {expectedFullAt:'2026-12-21T04:00:00+08:00',value:89,maximum:100}
  assert.equal(refillAt(s, now),now+60000)
  assert.equal(refillAt(s, now+60000),null)
  assert.equal(refillAt({...s,stale:true},now),null)
  assert.equal(refillAt({...s,expectedFullAt:null},now),null)
})
