<script setup>
import { computed, h } from 'vue'
import { rolePlays } from './role-plays.js'
import { progressLine } from './role-progress-lines.js'

const props = defineProps({
  game: { type: String, required: true }, response: Object,
  character: [String, Number], requestKey: { type: String, default: '' },
})
const selection = computed(() => rolePlays(props.game, props.response, props.character, props.requestKey))
const report = computed(() => selection.value.report)
const Line = ({ text }) => progressLine(h, text)
const summary = computed(() => {
  const view = report.value
  if (view.sections) return view.sections.flatMap(section => section.summary)
  const start = view.lines.findIndex(line => /^第 \d+ 件 · /.test(line))
  return start < 0 ? view.lines : view.lines.slice(0, start)
})
const details = computed(() => report.value.lines.filter(line => !summary.value.includes(line)))
</script>
<template>
  <section v-if="report" class="role-progress-panel" :data-game="game" aria-label="管家推荐">
    <div v-if="selection.names" class="segmented" role="group" aria-label="评分玩法" :aria-busy="selection.state.saving">
      <button v-for="name in selection.names" :key="name" type="button" :aria-pressed="name === selection.state.active"
              :disabled="selection.state.saving" @click="selection.choose(name)">{{ name }}</button>
    </div>
    <p v-if="selection.state?.error" role="alert">玩法没能保存，请重试。</p>
    <span class="rp-source">管家推荐</span>
    <h3 class="rp-heading">{{ report.title }}</h3>
    <Line v-for="(text, index) in summary" :key="index" :text="text" />
    <details v-if="details.length" :key="report.title + selection.state?.active">
      <summary>评分明细</summary>
      <Line v-for="(text, index) in details" :key="index" :text="text" />
    </details>
  </section>
</template>
<style scoped>
.role-progress-panel { --rp-line: var(--line); --rp-tone: var(--accent); padding: .85rem 1rem; margin-block: 1rem;
  border: 1px solid var(--rp-line); border-radius: .75rem; font-size: .875rem; font-variant-numeric: tabular-nums;
  line-height: 1.6; overflow-wrap: anywhere }
.segmented { flex-wrap: wrap; margin-bottom: .7rem }
.rp-heading { font-size: 1rem; font-weight: 650; margin: 0 0 .55rem; line-height: 1.6 }
.rp-source { float: right; font-size: .75rem; font-weight: 650; color: var(--rp-tone); line-height: 1.6rem }
.role-progress-panel :deep(ul) { padding: 0; margin: 0; list-style: none }
.role-progress-panel :deep(.rp-group + .rp-group) { border-top: 1px solid var(--rp-line); margin-top: .85rem; padding-top: .6rem }
.role-progress-panel :deep(.rp-metric), .role-progress-panel :deep(.rp-item) {
  display: flex; flex-wrap: wrap; align-items: baseline; column-gap: .45rem; margin: .3rem 0;
}
.role-progress-panel :deep(.rp-item) { margin: .8rem 0 .3rem; border-top: 1px solid var(--rp-line); padding-top: .75rem }
.role-progress-panel :deep(.rp-value) { font-size: 1.85rem; font-weight: 750; line-height: 1.22; letter-spacing: -.03em }
.role-progress-panel :deep(.rp-label) { font-weight: 600 }
.role-progress-panel :deep(.rp-number) { white-space: nowrap }
.role-progress-panel :deep(.rp-separator) { display: none }
.role-progress-panel :deep(.rp-item .rp-value) { font-size: 1.075rem }
.role-progress-panel :deep(.rp-grade) {
  display: inline-block; margin-inline-start: .4rem; color: var(--rp-tone); border-radius: .32rem; font-weight: 750; line-height: 1.7;
  background: color-mix(in srgb, currentColor 10%, transparent);
}
.role-progress-panel :deep(.rp-grade[data-grade^="S"]), .role-progress-panel :deep(.rp-grade[data-grade="ACE"]) {
  color: color-mix(in srgb, currentColor 42%, #c68400);
}
.role-progress-panel :deep(.rp-after) { font-size: .8rem; opacity: .8 }
.role-progress-panel :deep(.rp-row) { margin: .3rem 0 0 }
.role-progress-panel :deep(.rp-tag) { font-weight: 650; font-size: .8rem }
.role-progress-panel :deep([data-kind="高权重"] .rp-tag),
.role-progress-panel :deep([data-kind="优先"] .rp-tag) { color: var(--rp-tone) }
.role-progress-panel :deep([data-kind="高权重"] .rp-tag)::before { content: '★ '; color: #b88513 }
.role-progress-panel :deep([data-kind="低权重"] .rp-tag)::before { content: '◆ '; color: #5587c9 }
.role-progress-panel :deep(details) { margin-top: .65rem; font-size: .8125rem }
.role-progress-panel :deep(summary) { cursor: pointer; color: var(--rp-tone); font-weight: 600 }
.role-progress-panel :deep(summary:focus-visible) { outline: 2px solid currentColor; outline-offset: 3px }
.role-progress-panel :deep(.rp-notes) { font-size: .75rem }
</style>
