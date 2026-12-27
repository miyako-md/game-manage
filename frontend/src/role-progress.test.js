import { test } from 'node:test'
import assert from 'node:assert/strict'
import { progressFor, matchesOperator } from './role-progress.js'

const report = { title: '培养进度', lines: ['要求待核'] }
const received = { fetched_at: '2026-12-26T01:00:00+08:00', stale: false, role_progress: report }

test('a WuWa result is for the live request and the exact character, never a raw archive', () => {
  const answer = { ...received, payload: { character_id: '1205', data: { role: { role_id: 1205 } } }, progressKey: 'q2' }
  const read = (data, key = 'q2') => progressFor('wuthering_waves', data, '1205', key)
  assert.equal(read(answer), report)
  assert.equal(read(answer, 'q3'), null)
  assert.equal(read(answer, ''), null)
  assert.equal(read({ ...answer, payload: { ...answer.payload, data: { role: { role_id: 1109 } } } }), null)
  assert.equal(read({ ...answer, stale: true }), null)
  assert.equal(read({ ...answer, role_progress: null, payload: { ...answer.payload, role_progress: report } }), null)
})

test('a Rover form must agree with the selected roster element', () => {
  const answer = { ...received, role_progress: { ...report, form_attribute: '导电' },
    payload: { character_id: '1309', data: { role: { role_id: 1309 } } }, progressKey: 'q1' }
  const read = progressAttribute => progressFor('wuthering_waves', { ...answer, progressAttribute }, '1309', 'q1')
  assert.equal(read('导电'), answer.role_progress)
  assert.equal(read(''), answer.role_progress)
  assert.equal(read('气动'), null)
})

test('NTE uses one matching roster entry and a separately projected result', () => {
  const answer = { ...received, role_progress: { 1052: report }, payload: { entries: [{ id: '1052' }] } }
  assert.equal(progressFor('nte', answer, '1052'), report)
  assert.equal(progressFor('nte', answer, '1001'), null)
  assert.equal(progressFor('nte', { ...answer, payload: { entries: [{ id: 1052 }, { id: '1052' }] } }, 1052), null)
  assert.equal(progressFor('nte', { ...answer, state: 'error' }, '1052'), null)
  assert.equal(progressFor('nte', { ...answer, readError: 'failed' }, '1052'), null)
  assert.equal(progressFor('nte', { ...answer, reading: true }, '1052'), null)
  assert.equal(progressFor('nte', { ...answer, game_id: 'endfield' }, '1052'), null)
  assert.equal(progressFor('nte', { ...answer, role_progress: { 1052: { title: '训练', lines: [{}] } } }, 1052), null)
})

test('Endfield needs the selected operator and a successful detail response', () => {
  const answer = { ...received, operator: { id: 'op-1', char_id: 'perlica' } }
  assert.equal(progressFor('endfield', answer, 'op-1'), report)
  assert.equal(progressFor('endfield', answer, 'op-2'), null)
  assert.equal(progressFor('endfield', { ...answer, error: 'failed' }, 'op-1'), null)
  assert.equal(progressFor('endfield', { ...answer, operator: null }, 'op-1'), null)
  assert.equal(progressFor('other', answer, 'op-1'), null)
})

test('Endfield never borrows another operator’s loadout or definition', () => {
  const item = { id: 'a', char_id: 'perlica', name: '佩丽卡' }
  assert.ok(matchesOperator(item, { ...item, level: 30 }))
  assert.ok(matchesOperator(item, { id: 'a' }))
  for (const different of [{ id: 'b' }, { char_id: 'another' }, { name: '其他' }, { identity_conflict: true }]) {
    assert.equal(matchesOperator(item, { ...item, ...different }), false)
    assert.equal(matchesOperator({ ...item, ...different }, item), false)
  }
  assert.equal(progressFor('endfield', { ...received, operator: { ...item, identity_conflict: true } }, 'a'), null)
})
