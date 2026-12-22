<script setup>
import { computed } from 'vue'
import { tokenizeGuide } from '../../../wuwa-icons.js'
import GameIcon from './GameIcon.vue'
/** The advice in its own words, with a small picture before every name the catalogue knows. Order and ranking are the author's. */
const props = defineProps({ text: { type: String, required: true }, section: { type: String, required: true }, characterId: { type: String, required: true } })
const tokens = computed(() => tokenizeGuide(props.text, props.section, props.characterId))
</script>
<template>
  <p class="leading-8 [overflow-wrap:anywhere]"><template v-for="(token, index) in tokens" :key="index"><span v-if="token.entity" class="mx-0.5 inline-flex items-center gap-1 align-middle leading-snug font-medium"><template v-if="token.art?.length > 1"><GameIcon v-for="skill in token.art" :key="skill.name" size="sm" dark :src="skill.icon" :name="skill.name" /></template><GameIcon v-else-if="token.icon" size="sm" :dark="['skill_priority', 'echo_stats'].includes(section)" :src="token.icon" :name="token.name" />{{ token.text }}<span v-if="token.art?.length > 1" class="text-muted-foreground text-[13px] font-normal">（{{ token.art.map(skill => skill.name).join('、') }}）</span></span><template v-else>{{ token.text }}</template></template></p>
</template>
