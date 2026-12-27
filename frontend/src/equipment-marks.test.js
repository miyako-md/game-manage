import test from 'node:test'
import assert from 'node:assert/strict'
import { equipmentMarks } from './equipment-marks.js'

const mark = (position, limit, tones = ['high', 'low', 'none', 'high']) =>
  ({ position, limit, tones, main: 'ok', tip: '', grade: 'SS', score: '18.20' })

test('WuWa badges and tones follow original positions even around empty slots and rows', () => {
  const echo = { sub_props: [null, {}, {}, {}, {}] }
  const worn = [null, echo]
  const result = equipmentMarks('wuthering_waves', [mark(2, 50, ['', 'low', 'none', 'high', 'high'])], worn)
  assert.equal(result.get(echo).value, '18.20')
  assert.equal(result.get(echo).tones[1], 'low')
  assert.equal(result.get(echo).max, 50)
  assert.equal(result.get(echo).grade, 'SS')
  assert.equal(equipmentMarks('wuthering_waves', undefined, worn), null)
})

test('NTE keeps original core offsets, size checks and row holes even if the display skips them', () => {
  const core = { properties: [{}, {}, {}, {}] }, drive = { id: 'cell3_24', properties: [null, {}, {}, {}] }
  const suit = { core: [core, null], pie: [null, drive] }
  const result = equipmentMarks('nte', [mark(1, 100), mark(4, 30)], suit)
  assert.equal(result.get(core).max, 100)
  assert.equal(result.get(drive).max, 30)
  assert.equal(result.get(drive).tones[1], 'low')
  assert.equal(equipmentMarks('nte', [mark(4, 40)], suit).size, 0)
  assert.equal(equipmentMarks('nte', [mark(1, 100), mark(1, 100)], suit).size, 0)
})

test('missing, ambiguous or malformed marks in a reviewed view never pull in older badges', () => {
  const core = { properties: [{}, {}, {}, {}] }, row = mark(1, 100)
  for (const marks of [[], [null], [mark(1, 100, ['high'])], [mark(1, 100, ['high','low','none','bad'])],
    [{ ...row, score: '150.00' }], [{ ...row, grade: 'other' }], [mark(2, 100)],
    [{ ...row, main: 'change', tip: 3 }], [{ ...row, main: 'invalid' }]]) {
    assert.equal(equipmentMarks('nte', marks, { core: [core] }).size, 0)
  }
  const partial = { ...row, score: null, grade: undefined, tip: '优先双暴' }
  const item = equipmentMarks('nte', [partial], { core: [core] }).get(core)
  assert.equal(item.value, null)
  assert.equal(item.tip, '优先双暴')
  assert.equal(equipmentMarks('nte', [{ ...row, main: 'change', tip: '主属性选暴击' }], { core: [core] }).get(core).advice, '主属性选暴击')
})
