import test from 'node:test'
import assert from 'node:assert/strict'
import { loadWeb, mount } from '../test-utils/mount.js'

const { Daily } = await loadWeb(`export { default as Daily } from '@/today/Daily.vue'`)
const row = (id, done, group = 'day') => ({ id, game: 'nte', kind: '日常', title: id, detail: '每日，读取时 1', current: 1, total: 1, done, group })
const note = (t, ...rows) => { mount(t, Daily, { cards: [{ game_id: 'nte', display_name: '异环' }], rows }); return document.body.lastElementChild.querySelector('h3 .ml-auto').textContent }

test('a game is only finished when none of its tasks waits for news', t => {
  assert.equal(note(t, row('日常', true), row('周常', true)), '都做完了')
  assert.equal(note(t, row('日常', true), row('周常', false, 'pending')), '部分待更新')
  assert.equal(note(t, row('日常', false), row('周常', false, 'pending')), '还差 1 项')
  assert.equal(note(t, row('日常', false, 'pending')), '待更新')
})
