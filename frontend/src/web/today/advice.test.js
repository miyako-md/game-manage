import test from 'node:test'
import assert from 'node:assert/strict'
import { advice, leftToDo, mostUrgent } from './advice.js'

const now = Date.parse('2026-12-23T12:00:00+08:00'), HOUR = 3600000
const card = (game_id, display_name, stamina, more = {}) => ({ game_id, display_name, expired: false, stamina: { value: 100, maximum: 240, at: null, text: '', ...stamina }, ...more })
const full = card('nte', '异环', { state: 'full', value: 240 }), soon = card('wuthering_waves', '鸣潮', { state: 'filling', at: now + 2 * HOUR }), later = card('endfield', '终末地', { state: 'filling', at: now + 14 * HOUR })

test('full stamina comes first, then what fills up first, then an expired grant; old and unknown readings last', () => {
  const expired = card('nte', '异环', { state: 'old' }, { expired: true }), unknown = card('endfield', '终末地', { state: 'unknown' })
  assert.equal(mostUrgent([later, soon, full]), full)
  assert.equal(mostUrgent([later, soon]), soon)
  assert.equal(mostUrgent([unknown, expired]), expired)
  assert.equal(mostUrgent([unknown, later]), later)
})

test('the first screen says 已满 only for a current reading', () => {
  assert.equal(advice(full, [], now).title, '本性像素已满，先清它')
  const old = advice(card('nte', '异环', { state: 'old', value: 240 }), [], now)
  assert.equal(old.title, '本性像素是上次的数据'); assert.match(old.text, /上次读到 240 \/ 240，现在可能已经变了/)
  assert.doesNotMatch(old.title + old.text, /已满/)
  assert.match(advice(card('wuthering_waves', '鸣潮', { state: 'unknown', value: null, text: '尚未同步' }), [], now).title, /还不知道结晶波片有多少/)
  assert.deepEqual([advice(soon, [], now).title, advice(later, [], now).title], ['结晶波片快满了', '理智还早，不用急'])
  assert.match(advice(later, [], now).text, /明天 02:00 回满/)
})

test('an expired grant and a missing one lead to where they are fixed', () => {
  assert.equal(advice({ ...full, expired: true }, [], now).href, '#/accounts?login=nte')
  assert.equal(advice(card('endfield', '终末地', { state: 'none', value: null }), [], now).href, '#/accounts?focus=skland')
})

test('what is left names a difference or a remaining count, and leaves out old readings and other games', () => {
  const row = more => ({ game: 'nte', kind: '日常', done: false, group: 'day', detail: '', ...more })
  const rows = [row({ title: '日常活跃', current: 60, total: 100 }), row({ title: '周本剩余', group: 'undated', detail: '每周，剩 2 次' }), row({ title: '旧的', group: 'pending', detail: '上次读取 1 / 3' }), row({ title: '做完的', done: true, current: 1, total: 1 }), row({ title: '别的游戏', game: 'endfield', current: 0, total: 1 }), row({ title: '活动', kind: '活动' })]
  assert.deepEqual(leftToDo(rows, 'nte'), ['日常活跃还差 40', '周本还剩 2 次'])
  assert.match(advice(full, rows, now).text, /日常活跃还差 40，周本还剩 2 次。/)
})
