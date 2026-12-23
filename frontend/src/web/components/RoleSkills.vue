<script setup>
import { computed } from 'vue'
import Ring from './Ring.vue'
/** Skill levels as rings: [{ label, level, note }]. No source gives a maximum, so `top` only sets the scale of the drawing and the level is what is read out. */
const props = defineProps({ skills: { type: Array, required: true }, top: { type: Number, default: 10 } })
const scale = computed(() => Math.max(props.top, ...props.skills.map(skill => Number(skill.level) || 0)))
const COLUMNS = { 1: 'grid-cols-3', 2: 'grid-cols-3', 3: 'grid-cols-3', 4: 'grid-cols-4', 5: 'grid-cols-3 sm:grid-cols-5' }
</script>
<template>
  <ul class="grid gap-2 md:gap-2.5" :class="COLUMNS[skills.length] || 'grid-cols-3 sm:grid-cols-6'">
    <li v-for="(skill, index) in skills" :key="index" class="bg-muted text-muted-foreground flex min-w-0 flex-col items-center gap-1.5 rounded-[min(var(--radius),0.625rem)] border px-1 py-2.5 text-center text-[13px] leading-tight">
      <Ring :value="skill.level" :max="scale" :size="50" :stroke="4"><b :class="skill.level == null ? 'text-xs font-normal' : 'num text-foreground text-[1.375rem] leading-none'">{{ skill.level ?? '未知' }}</b></Ring>
      <span class="max-w-full [overflow-wrap:anywhere]">{{ skill.label }}<span class="sr-only">{{ skill.level == null ? '等级未知' : `${skill.level} 级` }}</span><span v-if="skill.note" class="block text-xs">{{ skill.note }}</span></span>
    </li>
  </ul>
</template>
