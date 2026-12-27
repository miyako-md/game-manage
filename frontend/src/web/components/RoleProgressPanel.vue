<script setup>
import { computed, defineAsyncComponent } from 'vue'
import { rolePlays } from '../../role-plays.js'

const props = defineProps({
  game: { type: String, required: true }, response: Object,
  character: [String, Number], requestKey: { type: String, default: '' }, editing: Boolean,
})
const selection = computed(() => rolePlays(props.game, props.response, props.character, props.requestKey))
const report = computed(() => selection.value.report)
// Only load an installed game's panel when the server has reviewed results.
// The account response never controls an import path.
const panel = computed(() => {
  const loaders = import.meta.glob([
    '../game/nte/RoleProgress.vue',
    '../game/endfield/TrainingReport.js',
    '../game/wuwa/TrainingProgress.js',
  ])
  const load = {
    nte: loaders['../game/nte/RoleProgress.vue'],
    endfield: loaders['../game/endfield/TrainingReport.js'],
    wuthering_waves: loaders['../game/wuwa/TrainingProgress.js'],
  }[props.game]
  return load && defineAsyncComponent(load)
})
const bindings = computed(() => {
  if (props.game === 'endfield') return { report: report.value }
  if (props.game === 'nte') return { view: report.value }
  return { view: report.value, scopeKey: props.requestKey, resultKey: props.response?.progressKey }
})
</script>
<template>
  <div v-if="report && panel" class="role-progress-panel" :data-game="game">
    <div v-if="selection.names" class="rp-plays" role="group" aria-label="评分玩法" :aria-busy="selection.state.saving">
      <button v-for="name in selection.names" :key="name" type="button" :aria-pressed="name === selection.state.active"
              :disabled="editing || selection.state.saving" @click="selection.choose(name)">{{ name }}</button>
    </div>
    <p v-if="selection.state?.error" class="rp-error" role="alert">玩法没能保存，请重试。</p>
    <span class="rp-source">管家推荐</span>
    <component :is="panel" :key="selection.state?.active" v-bind="bindings" />
  </div>
</template>
<style scoped>
.role-progress-panel {
  --rp-line: var(--border);
  --rp-tone: color-mix(in srgb, currentColor 46%, #009380);
  padding: 1rem;
  margin-block: 1rem;
  border: 1px solid var(--rp-line);
  border-radius: .8rem;
  font-size: .875rem;
  font-variant-numeric: tabular-nums;
  line-height: 1.6;
  overflow-wrap: anywhere;
  background: linear-gradient(122deg, color-mix(in srgb, var(--rp-tone) 6%, transparent), transparent 60%);
}
.role-progress-panel[data-game="nte"] { --rp-tone: color-mix(in srgb, currentColor 48%, #8551ce) }
.role-progress-panel[data-game="endfield"] { --rp-tone: color-mix(in srgb, currentColor 48%, #ae7806) }
.rp-plays { display: flex; flex-wrap: wrap; gap: .35rem; margin: -.2rem 0 .7rem }
.rp-plays button {
  cursor: pointer; min-height: 2.1rem; padding: .25rem .65rem; color: inherit; background: transparent;
  border-radius: .55rem; border: 1px solid var(--rp-line); font-size: .82rem; line-height: 1.35;
}
.rp-plays button[aria-pressed=true] {
  color: var(--rp-tone); font-weight: 650; border-color: currentColor;
  background: color-mix(in srgb, var(--rp-tone) 10%, transparent);
}
.rp-plays button:focus-visible { outline: 2px solid var(--rp-tone); outline-offset: 2px }
.rp-plays button:disabled { cursor: default; opacity: .7 }
.rp-error { margin: .2rem 0 .6rem; font-size: .82rem; color: var(--destructive, #b54032) }
.rp-source { float: right; font-size: .75rem; font-weight: 650; color: var(--rp-tone); line-height: 1.6rem }
.role-progress-panel :deep(.rp-heading) { font-size: 1rem; font-weight: 650; margin: 0 0 .55rem; line-height: 1.6 }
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
