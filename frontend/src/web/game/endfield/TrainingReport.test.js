import test from 'node:test'
import assert from 'node:assert/strict'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import TrainingReport from './TrainingReport.js'

const render = report => renderToString(createSSRApp({ render: () => h(TrainingReport, { report }) }))

test('missing or legacy data adds no visible content', async () => {
  for (const value of [null, {}, { score: 90 }, { title: '旧', lines: [] }]) {
    assert.equal(await render(value), '<!---->')
  }
})

test('renders server facts in order without evaluating HTML or recomputing', async () => {
  const lines = ['79.21 / 100 · 未达推荐', '先精四', '连携技、终结技', '档次待核']
  const html = await render({ title: '小刻 <img>', lines, score: 0 })
  assert.ok(html.includes('小刻 &lt;img&gt;'))
  assert.ok(lines.every((line, i) => html.indexOf(line) > (i ? html.indexOf(lines[i - 1]) : -1)))
})
