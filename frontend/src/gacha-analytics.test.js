import test from 'node:test'
import assert from 'node:assert/strict'
import { periodStats, countText } from './gacha-analytics.js'

test('distinguish zero, uncertain and unavailable', () => {
  assert.equal(countText(0, 'exact'), '0')
  assert.equal(countText(4, 'lower_bound'), '≥4')
  assert.equal(countText(0, 'unknown'), '未知')
  assert.equal(countText(null, 'exact'), '未知')
})
test('whole ledger, month of completion, unknown dates and discontinuities', () => {
  const pool = {total: 120, months: {'2026-03': 64, unknown: 1}, events: [
    {time:'2026-03-12', interval:5, up:false}, {time:'2026-03-12', interval:null, up:false},
    {time:'2026-03-01', interval:12, up:false}, {time:'2026-02-28', interval:1, up:true}, {},
  ]}
  const march = periodStats(pool, '2026-03')
  assert.deepEqual([march.total,march.count,march.min,march.max,march.average], [64,2,5,12,8.5])
  assert.equal(march.longest, 2)
  assert.equal(periodStats(pool, '').missRate, '75.0')
  assert.equal(periodStats(pool, '').total, 120)
  assert.equal(periodStats(pool, 'unknown').average, null)
  assert.equal(periodStats(pool, 'unknown').missRate, null)
})
