import test from 'node:test'
import assert from 'node:assert/strict'
import '../../test-utils/dom.js'
import { furnitureOf, garageOf, membersOf, ownedFirst, topSpeed } from './assets.js'

const car = (id, owned, speed) => ({ id, owned, base: speed == null ? [] : [{ name: '座位', value: '2' }, { name: '极速', value: speed }] })
const ids = rows => rows.map(row => row.id)

test('a top speed keeps the digits of the source; a placeholder or a missing one is none', () => {
  assert.deepEqual(topSpeed(car('a', true, '146 km/h')), { value: '146', unit: 'km/h' })
  assert.deepEqual(topSpeed(car('a', true, '0')), { value: '0', unit: '' })
  for (const none of [car('a', true, '-1'), car('a', true), car('a', true, ''), {}, null]) assert.equal(topSpeed(none), null)
})

test('the garage shows the car on display and the fastest owned ones first, and every car once', () => {
  const cars = [car('slow', true, '45'), car('gone', false, '300'), car('unknown', null, '400'), car('show', true, '90'), car('fast', true, '210 km/h'), car('mid', true, '120'), car('mute', true), car('last', true, '30')]
  const garage = garageOf(cars, 'show')
  assert.deepEqual([garage.display.id, ids(garage.beside), ids(garage.rest), ids(garage.missing)], ['show', ['show', 'fast', 'mid', 'slow'], ['mute', 'last', 'unknown'], ['gone']])
  const none = garageOf(cars, null)
  assert.equal(none.display, null); assert.deepEqual(ids(none.beside), ['fast', 'mid', 'show', 'slow'])
  assert.deepEqual(ids(garageOf([car('gone', false, '1')], 'elsewhere').beside), [])
  assert.deepEqual(ids(cars), ['slow', 'gone', 'unknown', 'show', 'fast', 'mid', 'mute', 'last'], 'the order of the source is not touched')
})

test('unknown ownership stands between owned and not owned, and makes a count of furniture a lower bound', () => {
  assert.deepEqual(ids(ownedFirst([car('no', false), car('?'), car('yes', true)])), ['yes', '?', 'no'])
  const piece = owned => ({ id: 'x', owned })
  assert.equal(furnitureOf({ furniture: [piece(true), piece(null), piece(false)] }).text, '家具 ≥1 / 3')
  assert.equal(furnitureOf({ furniture: [piece(true), piece(false)] }).text, '家具 1 / 2')
  assert.equal(furnitureOf({ furniture: [] }), null)
})

test('a team shows the characters its words name, in that order, once each and four at most', () => {
  const names = (name, description) => membersOf({ name, description }).map(row => row.name)
  assert.deepEqual(names('娜娜莉配队', '九原在后台，灵可补充，娜娜莉主攻。'), ['娜娜莉', '九原', '灵可'])
  assert.deepEqual(names('法帝娅配队', '也写作法蒂娅。'), ['法帝娅'], 'two spellings are one character')
  assert.equal(names('混合队', '真红、早雾、残虹、灵可、九原').length, 4)
  assert.deepEqual(names('主角·零配队', '没有写明其他队员。'), [], 'the protagonist is not guessed')
  assert.deepEqual(names(null, null), [])
})
