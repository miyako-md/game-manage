<script setup>
import { computed } from 'vue'
import { percentOf } from '../../dashboard.js'
/** A round meter. An unknown value draws only the track; it is never a zero. */
const props = defineProps({ value: [Number, String], max: [Number, String], label: String, size: { type: Number, default: 48 }, stroke: { type: Number, default: 4 }, muted: Boolean })
const percent = computed(() => percentOf(props.value, props.max))
const radius = computed(() => (props.size - props.stroke) / 2), length = computed(() => 2 * Math.PI * radius.value)
</script>
<template>
  <span class="relative inline-grid shrink-0 place-items-center" :style="{ width: size + 'px', height: size + 'px' }" :role="label ? 'img' : undefined" :aria-label="label ? percent == null ? `${label}：未知` : `${label}：${value} / ${max}` : undefined" :aria-hidden="label ? undefined : true">
    <svg :width="size" :height="size" class="absolute inset-0 -rotate-90"><circle :cx="size / 2" :cy="size / 2" :r="radius" fill="none" stroke="var(--track)" :stroke-width="stroke" /><circle v-if="percent" :cx="size / 2" :cy="size / 2" :r="radius" fill="none" stroke="var(--line, var(--foreground))" :stroke-width="stroke" stroke-linecap="round" class="transition-[stroke-dashoffset] duration-500" :class="muted && 'opacity-45'" :stroke-dasharray="length" :stroke-dashoffset="length * (1 - percent / 100)" /></svg>
    <span class="relative grid place-items-center"><slot /></span>
  </span>
</template>
