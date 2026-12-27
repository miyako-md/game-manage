import test from 'node:test'
import assert from 'node:assert/strict'
import { renderRoleProgress } from './role-progress.js'

const h = (tag, props, children) => ({ tag, props, children })

test('missing, malformed and legacy scores render nothing', () => {
  for (const view of [null, {}, { score: 95 }, { title: '旧版', lines: [] },
    { title: '异环', lines: ['已知', {}] }]) assert.equal(renderRoleProgress(h, view), null)
})

test('keeps the server subtotal, order, limitations and text-only children', () => {
  const lines = ['普攻、变轨（并列）', '整盘资料待确认', '副项潜力小计 113.56', '<b>文字</b>']
  const section = renderRoleProgress(h, { title: '异环 · 早雾', lines, score: 300, account: 'secret' })
  assert.equal(section.props['aria-label'], '异环 · 早雾')
  assert.deepEqual(section.children[1].props.map(li => li.children), lines)
  assert.doesNotMatch(JSON.stringify(section), /300|secret|innerHTML/)
})
