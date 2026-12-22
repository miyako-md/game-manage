<script setup>
import { computed, ref } from 'vue'
import { useElementSize } from '@vueuse/core'
import { smoothPath } from '../../chart-math.js'
/** One value over time: [{ label, value }] in order. Unknown values leave a gap. Point or use the arrow keys to read a value. */
const props = defineProps({ points: { type: Array, required: true }, label: { type: String, required: true }, unit: { type: String, default: '' }, height: { type: Number, default: 120 }, digits: { type: Number, default: 1 }, min: Number, max: Number })
const PAD = 8
const plot = ref(null), { width: measured } = useElementSize(plot), width = computed(() => measured.value || 320)
const known = computed(() => props.points.map((point, index) => ({ ...point, index })).filter(point => Number.isFinite(point.value)))
const coords = computed(() => {
  const values = known.value.map(point => point.value), span = Math.max(1, props.points.length - 1)
  let low = props.min ?? Math.min(...values), high = props.max ?? Math.max(...values)
  if (!(high > low)) { low -= 1; high += 1 }
  return known.value.map(point => ({ ...point, x: props.points.length > 1 ? PAD + point.index / span * (width.value - PAD * 2) : width.value / 2, y: PAD + (1 - (point.value - low) / (high - low)) * (props.height - PAD * 2) }))
})
const active = ref(-1), shown = computed(() => coords.value[active.value < 0 ? coords.value.length - 1 : active.value])
const text = value => value.toLocaleString('zh-CN', { maximumFractionDigits: props.digits }) + props.unit
function pointAt(event) {
  const x = event.clientX - plot.value.getBoundingClientRect().left
  active.value = coords.value.reduce((best, point, index) => Math.abs(point.x - x) < Math.abs(coords.value[best].x - x) ? index : best, 0)
}
function step(event) {
  const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key]
  if (!move) return
  event.preventDefault()
  active.value = Math.max(0, Math.min(coords.value.length - 1, (active.value < 0 ? coords.value.length - 1 : active.value) + move))
}
</script>
<template>
  <figure v-if="known.length">
    <div ref="plot" tabindex="0" role="group" :aria-label="`${label}，${known.length} 个数据点，左右键查看`" class="focus-visible:ring-ring/50 relative rounded-sm border-b outline-none focus-visible:ring-3" :style="{ height: height + 'px' }" @pointermove="pointAt" @pointerleave="active = -1" @keydown="step" @blur="active = -1">
      <svg :viewBox="`0 0 ${width} ${height}`" class="absolute inset-0 size-full" aria-hidden="true"><line v-if="active >= 0 && shown" :x1="shown.x" :x2="shown.x" y1="0" :y2="height" stroke="var(--input)" /><path v-if="coords.length > 1" :d="smoothPath(coords)" fill="none" stroke="var(--line, var(--foreground))" stroke-width="2" /><circle v-if="shown" :cx="shown.x" :cy="shown.y" r="4" fill="var(--line, var(--foreground))" stroke="var(--background)" stroke-width="2" /></svg>
      <p v-if="shown" aria-live="polite" class="bg-popover text-popover-foreground pointer-events-none absolute z-10 rounded-md border px-2 py-1 text-xs whitespace-nowrap" :class="shown.x > width * 0.6 ? '-translate-x-full' : ''" :style="{ left: shown.x + (shown.x > width * 0.6 ? -10 : 10) + 'px', top: Math.min(height - 34, Math.max(0, shown.y - 14)) + 'px' }"><b class="font-semibold">{{ text(shown.value) }}</b> {{ shown.label }}</p>
    </div>
    <figcaption class="text-muted-foreground mt-1 flex justify-between text-xs"><span>{{ points[0].label }}</span><span>{{ points.at(-1).label }}</span></figcaption>
    <ol class="sr-only"><li v-for="point in known" :key="point.index">{{ point.label }}：{{ text(point.value) }}</li></ol>
  </figure>
</template>
