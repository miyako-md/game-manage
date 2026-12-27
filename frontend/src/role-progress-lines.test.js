import assert from 'node:assert/strict'
import test from 'node:test'
import { h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { progressLine } from './role-progress-lines.js'

test('the headline and per-piece grades are typeset, never recalculated', async () => {
  for (const text of ['声骸品质 161.72 / 250（A）', '第 1 件（4 费） · 暴击 · 39.21 / 50（SS）',
    '第 2 件 · Ⅲ型驱动 22.94 / 30（SSS），已解锁 2/4', '空幕词条潜力 248.79 / 300（ACE）']) {
    const html = await renderToString(progressLine(h, text, 0))
    assert.match(html, /class="rp-grade"/)
    assert.equal(html.replace(/<[^>]+>/g, ''), text)
  }
})

test('a subtotal has no grade or invented denominator, and unknown text stays text', async () => {
  for (const text of ['角色和武器 37.75 / 40', '空幕词条潜力小计 99.41', '当前练度 60.28 / 100，距满分 39.72 分']) {
    const html = await renderToString(progressLine(h, text, 0))
    assert.match(html, /class="rp-value"/)
    assert.doesNotMatch(html, /rp-grade/)
    assert.equal(html.replace(/<[^>]+>/g, ''), text)
  }
  const other = await renderToString(progressLine(h, '主属性 <script> / 5', 0))
  assert.match(other, /&lt;script&gt;/)
})
