<script setup>
import { computed } from 'vue'
/** Counts as bars with their numbers: [{ label, value }]. The longest is the largest value, or `max`. An unknown value has no bar and is not counted in the shares. */
const props = defineProps({ rows: { type: Array, required: true }, label: { type: String, required: true }, unit: { type: String, default: '' }, max: Number, shares: Boolean })
const known = value => Number.isFinite(value)
const top = computed(() => props.max || Math.max(1, ...props.rows.map(row => known(row.value) ? row.value : 0)))
const sum = computed(() => props.rows.reduce((total, row) => total + (known(row.value) ? row.value : 0), 0))
const share = value => sum.value > 0 ? `${(value / sum.value * 100).toFixed(value / sum.value < 0.1 ? 1 : 0)}%` : ''
</script>
<template>
  <ul :aria-label="label">
    <li v-for="(row, index) in rows" :key="index" class="grid grid-cols-[minmax(0,7rem)_minmax(0,1fr)_auto] items-center gap-x-3 border-b py-1.5">
      <span class="[overflow-wrap:anywhere]">{{ row.label }}</span>
      <span aria-hidden="true"><i v-if="known(row.value) && row.value > 0" class="block h-2.5 rounded-r-[2px] bg-(--line)" :style="{ width: Math.max(1, Math.min(100, row.value / top * 100)) + '%' }" /></span>
      <span class="text-right" :class="shares && 'min-w-24'"><template v-if="known(row.value)"><b class="font-semibold">{{ row.value.toLocaleString('zh-CN') }}</b>{{ unit }}<span v-if="shares && share(row.value)" class="text-muted-foreground inline-block w-11 text-[13px]">{{ share(row.value) }}</span></template><span v-else class="text-muted-foreground">未知</span></span>
    </li>
  </ul>
</template>
