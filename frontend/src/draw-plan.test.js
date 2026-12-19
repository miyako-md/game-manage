import test from 'node:test'
import assert from 'node:assert/strict'
import { calculatePlan, createPlan, pools, resources } from './draw-plan.js'

const now = 1_800_000_000_000
const target = (pool, pulls, offset = 10) => ({ name: '目标', pool, pulls, deadline: now + offset })
const income = (resource, amount, offset) => ({ resource, amount, at: now + offset })
function fixture(game, balances, targets = [], income = []) {
  const plan = createPlan(game)
  Object.assign(plan.balances, balances)
  return { ...plan, targets, income }
}

test('blank is distinct from confirmed zero, with separate game currencies and pools', () => {
  for (const game of ['wuthering_waves', 'nte', 'endfield']) {
    const plan = createPlan(game)
    assert.equal(plan.calibratedAt, null)
    assert.equal(plan.useMoon, false)
    assert.deepEqual(pools(game).map(p => p.key), ['limited', 'standard', 'weapon'])
    const blank = calculatePlan(game, plan, now)
    assert.equal(blank.uncertain, true)
    assert.deepEqual(blank.available, {limited: 0, standard: 0, weapon: 0})
    for (const { key } of resources(game)) {
      assert.equal(plan.balances[key], null)
      plan.balances[key] = 0
    }
    assert.equal(calculatePlan(game, plan, now).uncertain, false)
    assert.equal(createPlan(game).balances.currency, null)
  }
})

test('鸣潮 optional moon conversion is 1:1, spent only once and never changes the draft', () => {
  const game = 'wuthering_waves'
  const plan = fixture(game, {currency:159, moon:1, limited:2, standard:3, weapon:4},
    [target('weapon', 5), target('limited', 3), target('standard', 3)])
  assert.deepEqual(calculatePlan(game, plan, now).available, {limited:2, standard:3, weapon:4})
  plan.useMoon = true
  const original = structuredClone(plan)
  const result = calculatePlan(game, plan, now)
  assert.deepEqual(result.available, {limited:3, standard:4, weapon:5})
  assert.deepEqual(result.targets.map(t => t.current), [5,2,3])
  assert.deepEqual(result.targets.map(t => t.gap), [0,1,0])
  assert.deepEqual(plan, original)
  plan.targets.reverse()
  assert.deepEqual(calculatePlan(game, plan, now).targets.map(t => t.current), [3,3,4])
})

test('异环 reserves tickets first, then shared currency, never moon', () => {
  const game = 'nte'
  const plan = fixture(game, {currency:319, limited:1, standard:2, weapon:0, moon:160},
    [target('limited',1), target('weapon',2), target('limited',1), target('standard',2)],
    [income('weapon',1,3),income('currency',1,5),income('moon',160,5)])
  plan.useMoon = true
  const result = calculatePlan(game, plan, now)
  assert.deepEqual(result.targets.map(t => t.current), [1,0,1,2])
  assert.deepEqual(result.targets.map(t => t.projected), [1,0,1,2])
})

test('异环 combines keys and currency into complete batches before allocating shared funds', () => {
  const plan = fixture('nte', {currency:479, limited:0, weapon:8},
    [target('weapon',11),target('limited',1)], [income('weapon',10,1)])
  const result = calculatePlan('nte',plan,now)
  assert.equal(result.available.weapon,10)
  assert.deepEqual(result.targets.map(t => t.required),[20,1])
  assert.deepEqual(result.targets.map(t => t.current),[10,0])
  assert.deepEqual(result.targets.map(t => t.projected),[20,0])
  plan.balances.currency--
  plan.balances.weapon--
  assert.equal(calculatePlan('nte',plan,now).available.weapon,0)
})

test('priority preserves earlier funds when high priority can use later arrivals', () => {
  const game = 'nte'
  const plan = fixture(game, {currency:160, limited:1, weapon:9},
    [target('limited',2), target('weapon',1,4), target('limited',1,3)],
    [income('limited',1,8),income('currency',159,10),income('currency',1,7)])
  const result = calculatePlan(game,plan,now)
  assert.deepEqual(result.targets.map(t => t.current), [2,0,0])
  assert.deepEqual(result.targets.map(t => t.projected), [2,10,1])
})

test('past income requires manual calibration, cutoff is inclusive, closed targets consume nothing', () => {
  const game = 'nte'
  const plan = fixture(game, {currency:160, limited:0},
    [target('limited',5,0),target('limited',5,5)],
    [-1,0,1,5,6].map(t => income('limited',1,t)))
  const {targets} = calculatePlan(game,plan,now)
  assert.equal(targets[0].expired,true)
  assert.equal(targets[0].gap,0)
  assert.equal(targets[1].current,1)
  assert.equal(targets[1].projected,3)
  assert.equal(targets[1].gap,2)
  assert.equal(calculatePlan(game,plan,now+5).targets[1].expired,true)
})

test('终末地 weapon quota is independent of jade and can only pay for whole ten-pulls', () => {
  const game = 'endfield'
  const plan = fixture(game, {currency:999, limited:1, standard:0, weapon:3959},
    [target('weapon',11),target('standard',1),target('limited',2),target('weapon',1)],
    [income('weapon',1,1), income('currency',1,2)])
  const result = calculatePlan(game, plan, now)
  assert.deepEqual(result.available, {limited:2,standard:1,weapon:10})
  assert.deepEqual(result.targets.map(t => t.required), [20,1,2,10])
  assert.deepEqual(result.targets.map(t => t.current), [10,1,1,0])
  assert.deepEqual(result.targets.map(t => t.projected), [20,1,2,0])
  assert.deepEqual(result.targets.map(t => t.gap), [0,0,0,10])
  plan.balances.weapon = 1979
  assert.equal(calculatePlan(game, plan, now).available.weapon, 0)
})

test('unknown ticket stock can affect later shared currency, never unrelated quota', () => {
  const game = 'endfield'
  const plan = fixture(game, {currency:500, standard:0, weapon:0},
    [target('limited',1),target('standard',1),target('weapon',1)])
  const result = calculatePlan(game, plan, now)
  assert.deepEqual(result.uncertainPools, {limited:true,standard:false,weapon:false})
  assert.deepEqual(result.targets.map(t => t.uncertain), [true,true,false])
})

test('incomplete editor rows are ignored without shifting target indices', () => {
  const game = 'nte'
  const plan = fixture(game, {currency:160, limited:0},
    [{},target('limited',0),target('limited',2)],
    [{},income('limited',-5,1),income('limited',1.5,2),income('unknown',50,3)])
  const result = calculatePlan(game,plan,now)
  assert.deepEqual(result.targets.map(t => t.invalid), [true,true,false])
  assert.deepEqual(result.targets.map(t => t.projected), [0,0,1])
})

test('a late receipt cannot replace cash reserved for a different pool', () => {
  const game = 'nte'
  const plan = fixture(game, {currency:160, limited:1, weapon:0},
    [target('limited',2), target('weapon',2,4), target('limited',1,4)],
    [income('weapon',1,8)])
  const result = calculatePlan(game,plan,now)
  assert.deepEqual(result.targets.map(t => t.projected), [2,0,0])
})
