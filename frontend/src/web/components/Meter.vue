<script setup>
import { computed } from 'vue'
import { cn } from 'cn'
import { percentOf } from '../../dashboard.js'
/** An unknown value draws an empty track and says so; it is never a zero. */
const props = defineProps({ value: [Number, String], max: [Number, String], label: { type: String, required: true }, game: String })
defineOptions({ inheritAttrs: false })
const percent = computed(() => percentOf(props.value, props.max))
</script>
<template>
  <span v-bind="{ ...$attrs, class: undefined }" role="img" :aria-label="percent == null ? `${label}：未知` : `${label}：${value} / ${max}`" :class="cn('bg-track block h-[5px] w-full overflow-hidden rounded-full', game && 'line-' + game, $attrs.class)">
    <span v-if="percent != null" class="block h-full rounded-full" :style="{ width: percent + '%', background: game ? 'var(--line)' : 'var(--foreground)' }" />
  </span>
</template>
