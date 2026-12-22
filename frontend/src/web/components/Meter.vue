<script setup>
import { computed } from 'vue'
import { percentOf } from '../../dashboard.js'
/** An unknown value draws an empty track and says so; it is never a zero. */
const props = defineProps({ value: [Number, String], max: [Number, String], label: { type: String, required: true }, game: String })
const percent = computed(() => percentOf(props.value, props.max))
</script>
<template>
  <span role="img" :aria-label="percent == null ? `${label}：未知` : `${label}：${value} / ${max}`" :class="game && 'line-' + game" class="bg-muted block h-1.5 w-full overflow-hidden rounded-[2px]">
    <span v-if="percent != null" class="block h-full rounded-r-[2px]" :style="{ width: percent + '%', background: game ? 'var(--line)' : 'var(--foreground)' }" />
  </span>
</template>
