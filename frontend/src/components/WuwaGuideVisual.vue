<script setup>
import { computed } from 'vue'
import { tokenizeGuide } from '../wuwa-icons.js'
import WuwaIcon from './WuwaIcon.vue'
import {guideAtoms} from '../qq-image/guide-presentation.js'
// Category marks when there is no verified character-specific skill artwork.
const marks = {
  常态攻击:'M5 19 19 5l-2 7-7 6M6 13l5 5M5 19l-1 1',
  共鸣技能:'M14 2 5 14h6l-1 8 9-13h-6z',
  共鸣回路:'M18 7a8 8 0 1 0 1 9M18 3v5h-5M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  共鸣解放:'M12 2l2.5 7.5L22 12l-7.5 2.5L12 22l-2.5-7.5L2 12l7.5-2.5zM5 5l1 1M18 18l1 1',
  变奏技能:'M4 6l6 6-6 6M12 6l6 6-6 6',
  固有技能:'M12 2 4 7v6q0 5 8 9 8-4 8-9V7zM8 12h8M12 8v8',
}
const props = defineProps({ text: { type: String, default: '' }, sectionKey: { type: String, required: true }, characterId: { type: [String, Number], required: true },imageMode:Boolean })
const tokens = computed(() => {const raw=tokenizeGuide(props.text, props.sectionKey, props.characterId);return props.imageMode?guideAtoms(raw):raw})
</script>
<template>
  <div class="guide-visual-flow" :class="`visual-${sectionKey}`">
    <template v-for="(token, i) in tokens" :key="i">
      <span v-if="token.entity" class="guide-atom"><span class="guide-entity" :class="{ 'wiki-skill':token.art?.length }" :title="token.name">
        <svg v-if="!token.icon && marks[token.skillType]" viewBox="0 0 24 24" width="44" height="44"
          fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <title>{{ token.skillType }} · 技能类别</title><path :d="marks[token.skillType]" />
        </svg>
        <span v-else-if="token.art?.length > 1" class="passive-pair">
          <span v-for="skill in token.art" :key="skill.name">
            <WuwaIcon :src="skill.icon" :name="skill.name" />
            <small>{{ skill.name }}</small>
          </span>
        </span>
        <WuwaIcon v-else :src="token.icon" :name="token.name" :size="sectionKey === 'echo_stats' ? 'small' : 'normal'" />
        <span>{{ token.text }}</span>
      </span><span v-if="token.trailing" class="guide-punctuation">{{token.trailing}}</span></span>
      <span v-else class="guide-connector">{{ token.text }}</span>
    </template>
  </div>
</template>
<style scoped>
.guide-visual-flow { line-height: 2; padding: 12px 0; color: var(--text); overflow-wrap: anywhere; }
.guide-entity { display: inline-flex; flex-direction: column; align-items: center; justify-content: center; vertical-align: middle; gap: 4px; padding: 6px 8px; margin: 3px; border-radius: var(--radius-well); background: var(--card-bg); font-size: 12px; line-height: 1.5; text-align: center; max-width: 126px; }
.guide-connector { font-size: 13px; color: var(--text-muted); white-space: pre-wrap; }
.visual-echo_stats .guide-entity { flex-direction: row; padding: 3px 8px 3px 4px; }
.visual-skill_priority .guide-entity { min-width: 72px; }
/* The official wiki uses dark line art on transparent backgrounds. */
.wiki-skill :deep(.wuwa-item-icon) { background:#e2eaf4 !important; padding:3px; box-sizing:border-box; }
.passive-pair { display:flex; gap:4px; }
.passive-pair > span { display:grid; justify-items:center; width:48px; }
.passive-pair small { font-size:11px; line-height:1.3; margin-top:3px; }
.lab-sheet .passive-pair > span { width:76px; white-space:normal; }
.lab-sheet .passive-pair small { font-size:15px; }
@media (max-width:640px) { .guide-entity { max-width: 112px; margin: 2px; padding: 4px; } }
</style>
