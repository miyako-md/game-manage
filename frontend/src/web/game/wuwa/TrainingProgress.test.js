import assert from 'node:assert/strict'
import test from 'node:test'
import { h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import TrainingProgress from './TrainingProgress.js'

const view = {
  schema: 'wuwa-progress-v1', title: '长离 · 速切输出',
  sections: [
    { heading: '培养进度', summary: ['85.53 / 100 · 未达推荐', '先突破 · 未分先后'], details: ['按需 <b>变奏</b>'] },
    { heading: '声骸品质与适配', summary: ['161.72 / 250', '触发时溢出 12.5 个百分点'], details: ['第 5 件 11.10'] },
  ],
  notes: ['非官方 · 游戏管家推荐'],
}
const render = props => renderToString(h(TrainingProgress, { scopeKey: 'now', resultKey: 'now', view, ...props }))

test('renders the two server summaries and expandable details as text', async () => {
  const html = await render()
  for (const line of ['85.53 / 100', '先突破 · 未分先后', '161.72 / 250', '触发时溢出 12.5', '第 5 件 11.10', '&lt;b&gt;'])
    assert.ok(html.includes(line))
  assert.equal(html.match(/<details/g).length, 3)
  assert.match(html, /评分依据/)
  assert.ok(!html.includes('<b>'))
})

test('no visible change for missing, malformed, stale, unscoped or legacy results', async () => {
  for (const props of [{ view: null }, { view: { value: 168.16, grade: 'a' } }, { resultKey: 'previous' },
    { scopeKey: '', resultKey: '' }, { view: { ...view, sections: [null, null] } }])
    assert.equal(await render(props), '<!---->')
})

test('equipment only leaves no empty training heading or detail control', async () => {
  const sections = [
    { heading: '培养进度', summary: [], details: [] },
    { heading: '声骸', summary: ['声骸品质 161.72 / 250（A）'], details: [] },
  ]
  const html = await render({ view: { ...view, sections } })
  assert.ok(html.includes('161.72'))
  assert.doesNotMatch(html, /培养进度|声骸明细/)
  assert.equal(html.match(/<details/g).length, 1)
  assert.match(html, /评分依据/)
})
