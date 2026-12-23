<script setup>
import { computed } from 'vue'
import Meter from '@/components/Meter.vue'
/** Stars, stages or rounds as one small block each. Too many of them, or no known limit, become a plain meter. */
const props = defineProps({ value: Number, max: Number, label: { type: String, required: true }, game: String })
const blocks = computed(() => Number.isInteger(props.max) && props.max > 0 && props.max <= 15)
</script>
<template>
  <span v-if="blocks" class="flex gap-1" role="img" :aria-label="value == null ? `${label}：未知` : `${label}：${value} / ${max}`"><i v-for="index in max" :key="index" class="h-[5px] flex-1 rounded-[2px]" :class="[value != null && index <= value ? 'bg-(--line)' : 'bg-track', max < 8 && 'max-w-10']" /></span>
  <Meter v-else :value="value" :max="max" :game="game" :label="label" />
</template>
