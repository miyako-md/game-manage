<script setup>
import { computed } from 'vue'
/** Parts of one total as a bar and a legend: [{ key, label, value }]. An unknown count is named and draws nothing; `total` leaves the unstated rest empty. */
const props = defineProps({ parts: { type: Array, required: true }, label: { type: String, required: true }, unit: { type: String, default: '' }, total: Number, rising: Boolean })
const known = computed(() => props.parts.filter(part => part.value > 0)), sum = computed(() => known.value.reduce((all, part) => all + part.value, 0))
const whole = computed(() => Math.max(sum.value, Number.isFinite(props.total) ? props.total : 0))
// One hue in steps: the strongest for the first part, or for the last when the parts rise.
const color = index => {
  const end = props.parts.length - 1, step = end ? index / end : props.rising ? 1 : 0
  return `color-mix(in oklab, var(--line) ${Math.round(100 - 72 * (props.rising ? 1 - step : step))}%, var(--background))`
}
const share = part => whole.value && part.value != null ? `${(part.value / whole.value * 100).toFixed(part.value / whole.value < 0.1 ? 1 : 0)}%` : ''
</script>
<template>
  <div>
    <div role="img" :aria-label="`${label}：${parts.map(part => `${part.label} ${part.value ?? '未知'}`).join('，')}`" class="bg-muted flex h-2.5 gap-0.5 overflow-hidden rounded-[2px]"><template v-for="(part, index) in parts" :key="part.key"><i v-if="part.value > 0" :style="{ flex: part.value, background: color(index) }" /></template><i v-if="whole > sum" :style="{ flex: whole - sum }" /></div>
    <ul class="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-[13px]"><li v-for="(part, index) in parts" :key="part.key" class="flex items-center gap-1.5"><i class="size-2.5 rounded-[2px]" :style="{ background: color(index) }" aria-hidden="true" />{{ part.label }}<b class="font-semibold">{{ part.value ?? '未知' }}{{ part.value == null ? '' : unit }}</b><span v-if="share(part)" class="text-muted-foreground">{{ share(part) }}</span></li></ul>
  </div>
</template>
