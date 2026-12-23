<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { StarIcon } from '@lucide/vue'
import { browserCalendarPosition, browserDayStart } from '../../calendar.js'
import { Button } from '@/components/ui/button'
import LineBadge from '@/components/LineBadge.vue'
import { until } from '@/app/format.js'
import { useWorkspace } from '@/app/workspace.js'
import { endLabel, localDay } from './model.js'

/** One bar per event under its game. The name is the button; the bar repeats it for the mouse. */
const props = defineProps({ events: { type: Array, required: true }, range: { type: Object, required: true }, now: { type: Number, required: true } })
const emit = defineEmits(['today'])
const { marks, openEvent, gameOf } = useWorkspace()
const scroller = ref(null)
const at = time => browserCalendarPosition(time, props.range)
const cells = computed(() => props.range.days.map(day => ({ ...day, x: at(day.timestamp), today: day.timestamp === browserDayStart(props.now) })))
const cellWidth = computed(() => 100 / cells.value.length)
const rowOf = event => {
  const { kind, start, end, left, width, permanent, clippedStart, clippedEnd } = event.geometry
  if (kind === 'range') return { left, width, cutStart: clippedStart, cutEnd: clippedEnd || permanent, text: endLabel(event), late: left + width > 82, future: start > props.now && left - at(props.now) > 7 ? `${until(start, props.now)}开始` : '' }
  // Only one end is known, or neither: a mark on that day, or a word beside today.
  return { left: Math.min(98, Math.max(0, kind === 'point' ? left : at(props.now))), point: kind === 'point', text: kind === 'point' && end == null ? `${localDay(start)} 起，${endLabel(event)}` : endLabel(event), late: kind === 'point' && left > 70 }
}
const lanes = computed(() => {
  const order = [...new Set(props.events.map(event => event.gameId))]
  return order.map(game => ({ game, rows: props.events.filter(event => event.gameId === game).sort((a, b) => (a.geometry.end ?? Infinity) - (b.geometry.end ?? Infinity)).map(event => ({ event, mark: marks.markOf(event), ...rowOf(event) })) }))
})
const months = computed(() => cells.value.filter((cell, index) => index === 0 || cell.day === 1).map(cell => ({ x: cell.x, label: `${cell.month}月` })))
// The view opens on today, a third of the way in.
async function showToday() {
  await nextTick()
  const box = scroller.value, label = box?.querySelector('[data-label]')?.offsetWidth || 0
  if (box) box.scrollLeft = Math.max(0, (box.scrollWidth - label) * at(props.now) / 100 - (box.clientWidth - label) / 3)
}
onMounted(showToday)
watch(() => `${props.range.start}:${props.range.end}`, showToday)
</script>
<template>
  <div v-if="!events.length" class="flex flex-col items-center gap-3 px-4 py-14 text-center"><p class="font-medium">这段时间没有活动</p><Button variant="outline" size="sm" @click="emit('today')">回到今天</Button></div>
  <div v-else ref="scroller" class="focus-visible:ring-ring/50 overflow-x-auto outline-none focus-visible:ring-3" tabindex="0" role="region" aria-label="活动时间轴，可横向滚动">
    <div class="grid grid-cols-[8.5rem_minmax(0,1fr)] md:grid-cols-[14rem_minmax(0,1fr)]" :style="{ minWidth: `calc(9rem + ${cells.length * 1.75}rem)` }">
      <div data-label class="bg-card sticky left-0 z-10 border-r border-b" />
      <div class="border-b" aria-hidden="true">
        <div class="text-muted-foreground relative h-5 text-xs"><span v-for="month in months" :key="month.x" class="absolute top-1 pl-1.5 whitespace-nowrap" :style="{ left: month.x + '%' }">{{ month.label }}</span></div>
        <div class="flex"><div v-for="cell in cells" :key="cell.timestamp" class="flex-1 pb-1.5 text-center text-xs" :class="[cell.weekend && 'bg-muted/60', cell.today ? 'text-now font-semibold' : 'text-muted-foreground']"><span class="block text-[11px]">{{ cell.weekday }}</span>{{ cell.day }}</div></div>
      </div>
      <template v-for="lane in lanes" :key="lane.game">
        <template v-for="(row, index) in [null, ...lane.rows]" :key="row ? row.event.id : lane.game">
          <div v-if="!row" class="bg-card sticky left-0 z-10 flex items-center gap-2 border-r px-3 pt-3 pb-1 font-semibold"><LineBadge :game="lane.game" />{{ gameOf(lane.game).display_name }}</div>
          <button v-else type="button" class="bg-card hover:bg-muted focus-visible:ring-ring/50 sticky left-0 z-10 flex min-h-9 items-center gap-1.5 border-r px-3 text-left outline-none focus-visible:ring-3 focus-visible:ring-inset pointer-coarse:min-h-11" :class="index === lane.rows.length && 'border-b'" @click="openEvent(row.event)">
            <StarIcon v-if="row.mark.follow" class="size-3.5 shrink-0 fill-current" aria-label="已关注" /><span class="truncate" :class="row.mark.done && 'text-muted-foreground line-through'" :title="row.event.name">{{ row.event.name || '未命名活动' }}</span><span class="sr-only">，{{ row.event.status }}，{{ row.text }}{{ row.mark.done ? '，已完成' : '' }}</span>
          </button>
          <div class="relative" :class="['line-' + lane.game, index === lane.rows.length && 'border-b']" aria-hidden="true">
            <i v-for="cell in cells.filter(cell => cell.weekend)" :key="cell.timestamp" class="bg-muted/60 absolute inset-y-0" :style="{ left: cell.x + '%', width: cellWidth + '%' }" />
            <i v-if="at(now) >= 0 && at(now) <= 100" class="bg-now absolute inset-y-0 w-0.5" :style="{ left: at(now) + '%' }" />
            <template v-if="row">
              <i v-if="row.width != null" class="absolute top-1/2 block h-6 -translate-y-1/2 cursor-pointer" :class="[row.event.banner ? 'bg-(--line)' : 'bg-[color-mix(in_oklab,var(--line)_32%,var(--card))]', !row.cutStart && 'rounded-l-md', row.event.estimated ? 'estimated' : !row.cutEnd && 'rounded-r-md', row.mark.done && 'opacity-45']" :style="{ left: row.left + '%', width: `max(3px, ${row.width}%)` }" @click="openEvent(row.event)" />
              <i v-else-if="row.point" class="bg-card absolute top-1/2 block size-3 -translate-1/2 rotate-45 border-2 border-(--line)" :style="{ left: row.left + '%' }" />
              <span v-if="row.future" class="text-muted-foreground pointer-events-none absolute top-1/2 -translate-y-1/2 pr-1.5 text-xs whitespace-nowrap" :style="{ right: 100 - row.left + '%' }">{{ row.future }}</span>
              <span class="pointer-events-none absolute top-1/2 -translate-y-1/2 text-xs whitespace-nowrap" :class="[row.late ? 'pr-1.5' : row.width == null ? 'pl-3' : 'pl-1.5', row.late && row.width != null && row.event.banner && 'text-(--line-on)']" :style="row.late ? { right: 100 - (row.left + (row.width || 0)) + '%' } : { left: row.left + (row.width || 0) + '%' }">{{ row.text }}</span>
            </template>
          </div>
        </template>
      </template>
    </div>
  </div>
</template>
<style scoped>
/* An estimated end has no hard edge. */
.estimated { border-right: 3px dotted var(--card); background-image: repeating-linear-gradient(135deg, transparent 0 5px, color-mix(in oklab, var(--card) 55%, transparent) 5px 7px); }
</style>
