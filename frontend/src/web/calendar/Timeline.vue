<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { ChevronDownIcon } from '@lucide/vue'
import { useResizeObserver } from '@vueuse/core'
import { browserCalendarPosition, browserDayStart } from '../../calendar.js'
import { Button } from '@/components/ui/button'
import LineBadge from '@/components/LineBadge.vue'
import Picture from '@/components/Picture.vue'
import { eventPictures } from '@/app/art.js'
import { useWorkspace } from '@/app/workspace.js'
import EventWords from './EventWords.vue'
import { endWords, timeLeft } from './model.js'
import { DAY_WIDTH, foldLane, planLane } from './plan.js'

/** Each game's events as bars over the days. The words stay with the part of a bar that is on screen. */
const props = defineProps({ events: { type: Array, required: true }, range: { type: Object, required: true }, now: { type: Number, required: true } })
const emit = defineEmits(['today'])
const { marks, openEvent, gameOf, publicSnapshots } = useWorkspace()
const scroller = ref(null), view = ref(0), unfolded = ref(new Set())
const day = computed(() => Math.max(DAY_WIDTH, view.value / props.range.days.length)), total = computed(() => day.value * props.range.days.length), art = computed(() => view.value && view.value < 640 ? 72 : 96)
const nowAt = computed(() => browserCalendarPosition(props.now, props.range) / 100 * total.value)
// A month's name stays in sight while any of its days is.
const months = computed(() => props.range.days.reduce((all, { month, timestamp }, index) => {
  if (all.at(-1)?.month === month) all.at(-1).days++; else all.push({ month, index, days: 1, today: timestamp === browserDayStart(props.now) })
  return all
}, []).filter(({ days }, _, all) => all.length < 2 || days * day.value > 36))
const lanes = computed(() => {
  const games = [...new Set(props.events.map(event => event.gameId))]
  return games.map(game => {
    const events = props.events.filter(event => event.gameId === game), lane = planLane(events, { range: props.range, now: props.now, day: day.value, art: art.value, view: view.value || undefined }), folded = foldLane(lane, games.length > 1 ? 4 : 9)
    return { game, count: events.length, foldable: folded.hidden, ...unfolded.value.has(game) ? { ...lane, hidden: 0 } : folded }
  })
})
function fold(game) { const next = new Set(unfolded.value); if (!next.delete(game)) next.add(game); unfolded.value = next }
const look = bar => ({ quiet: marks.markOf(bar.event).done || bar.event.status.endsWith('已结束'), guess: bar.event.estimated && !bar.cutEnd, 'rounded-l-none! border-l-0!': bar.cutStart, 'rounded-r-none! border-r-0!': bar.cutEnd })
const more = event => [event.status, endWords(event), event.stale && '来源待更新', marks.markOf(event).done && '已完成'].filter(Boolean).join('，')

// The view opens a little before today, and keeps its place when the window changes.
async function showToday() {
  await nextTick()
  if (scroller.value) scroller.value.scrollLeft = Math.max(0, nowAt.value - view.value * (view.value < 640 ? 0.42 : 0.33))
}
const measure = () => { view.value = scroller.value?.clientWidth || 0 }
useResizeObserver(scroller, measure)
// The box is only there while there are events.
watch(scroller, box => { if (box) { measure(); showToday() } })
watch(() => `${props.range.start}:${props.range.end}`, showToday)
defineExpose({ showToday })
</script>
<template>
  <div v-if="!events.length" class="panel flex flex-col items-center gap-3 px-4 py-14 text-center"><p class="font-medium">这段时间没有活动</p><Button variant="outline" size="sm" @click="emit('today')">回到今天</Button></div>
  <div v-else ref="scroller" class="panel focus-visible:ring-ring/50 isolate overflow-x-auto outline-none [scrollbar-width:thin] focus-visible:ring-3" tabindex="0" role="region" aria-label="活动时间轴，可以左右滚动">
    <div class="relative" :style="{ width: total + 'px', '--view': view ? view + 'px' : '100%' }">
      <div class="num text-muted-foreground flex h-[50px] border-b text-center text-[13.5px] leading-tight" aria-hidden="true">
        <span v-for="cell in range.days" :key="cell.timestamp" class="shrink-0 pt-6" :class="cell.timestamp === browserDayStart(now) ? 'bg-now text-background rounded-t-md' : cell.weekend && 'bg-foreground/5'" :style="{ width: day + 'px' }">{{ cell.day }}</span>
        <span v-for="month in months" :key="month.index" class="absolute top-1.5" :style="{ left: month.index * day + 'px', width: month.days * day + 'px' }"><small class="sticky left-0 block w-fit rounded-sm px-1 font-sans text-xs font-bold whitespace-nowrap" :class="month.today ? 'bg-now text-background' : 'text-foreground'">{{ month.month }} 月</small></span>
      </div>
      <i v-if="nowAt >= 0 && nowAt <= total" class="bg-now pointer-events-none absolute top-[50px] bottom-0 z-1 w-0.5" :style="{ left: nowAt + 'px' }" aria-hidden="true" />
      <section v-for="lane in lanes" :key="lane.game" class="border-b pt-3.5 pb-2 last:border-b-0" :class="'line-' + lane.game" :aria-label="gameOf(lane.game).display_name">
        <h2 class="sticky left-4 z-2 mb-2.5 ml-4 flex w-max items-center gap-2 text-[15.5px] font-bold"><LineBadge :game="lane.game" />{{ gameOf(lane.game).display_name }}<span class="text-muted-foreground text-[13px] font-normal">{{ lane.count }} 项</span></h2>
        <div v-for="row in lane.rows" :key="row[0].event.id" class="relative mb-2 h-[54px]">
          <button v-for="bar in row" :key="bar.event.id" type="button" class="group/bar focus-visible:ring-ring/50 absolute inset-y-0 rounded-lg text-left outline-none focus-visible:ring-3" :style="{ left: bar.left + 'px', width: bar.width + 'px' }" :title="`${bar.event.name || '未命名活动'}\n${more(bar.event)}`" @click="openEvent(bar.event)">
            <span class="absolute inset-y-0 overflow-clip rounded-lg" :class="[bar.cutStart && 'rounded-l-none', bar.cutEnd && 'rounded-r-none']" :style="{ left: bar.barLeft + 'px', width: bar.barWidth + 'px' }">
              <span class="bar absolute inset-0 rounded-lg border" :class="look(bar)" :style="{ '--solid': bar.fade == null ? '100%' : bar.fade + 'px', '--begin': bar.pad + 'px' }" />
              <span class="sticky left-0 z-2 flex h-full w-fit max-w-[min(100%,var(--view))] items-center" :style="{ paddingLeft: bar.pad + 'px' }">
                <span class="h-full shrink-0 overflow-hidden" :style="{ width: Math.min(bar.barWidth - bar.pad, art) + 'px' }"><Picture :candidates="eventPictures(bar.event, publicSnapshots)" class="size-full object-cover object-[50%_25%]" :class="look(bar).quiet && 'opacity-45'" /></span>
                <EventWords v-if="bar.side === 'in'" class="px-3.5" :name="bar.event.name" :words="bar.words" :mark="marks.markOf(bar.event)" />
              </span>
            </span>
            <EventWords v-if="bar.side !== 'in'" class="absolute inset-y-0 z-2 flex flex-col justify-center px-2.5" :class="bar.side === 'left' && 'text-right'" :style="bar.side === 'left' ? { left: 0, right: bar.barWidth + 'px' } : { left: bar.barWidth + 'px', right: 0 }" :name="bar.event.name" :words="bar.words" :mark="marks.markOf(bar.event)" />
            <span class="sr-only">，{{ more(bar.event) }}</span>
          </button>
        </div>
        <div v-if="lane.loose.length" class="sticky left-4 mb-2 ml-4 flex w-fit max-w-[calc(var(--view)-2rem)] flex-wrap items-center gap-2">
          <button v-for="event in lane.loose" :key="event.id" type="button" class="bar quiet focus-visible:ring-ring/50 flex h-[54px] max-w-full items-center overflow-hidden rounded-lg border border-dashed text-left outline-none focus-visible:ring-3" @click="openEvent(event)"><Picture :candidates="eventPictures(event, publicSnapshots)" class="h-full w-[72px] shrink-0 object-cover object-[50%_25%]" /><EventWords class="px-3" :name="event.name" :words="timeLeft(event, now)" :mark="marks.markOf(event)" /></button>
        </div>
        <Button v-if="lane.foldable" variant="ghost" size="sm" class="text-muted-foreground sticky left-3 z-2 mb-1 ml-3" :aria-expanded="!lane.hidden" @click="fold(lane.game)">{{ lane.hidden ? `展开其余 ${lane.hidden} 个活动` : `收起 ${lane.foldable} 个活动` }}<ChevronDownIcon data-icon="inline-end" :class="!lane.hidden && 'rotate-180'" /></Button>
      </section>
    </div>
  </div>
</template>
<style scoped>
.bar { background: color-mix(in oklab, var(--line) 18%, var(--muted)); border-color: color-mix(in oklab, var(--line) 42%, var(--border)); transition: background 0.18s, border-color 0.18s; -webkit-mask: linear-gradient(90deg, transparent, #000 var(--begin, 0px), #000 var(--solid, 100%), transparent); mask: linear-gradient(90deg, transparent, #000 var(--begin, 0px), #000 var(--solid, 100%), transparent); }
.group\/bar:hover .bar, button.bar:hover { background: color-mix(in oklab, var(--line) 28%, var(--muted)); border-color: var(--line); }
.bar.quiet { background: var(--muted); border-color: var(--border); }
/* An estimated end is no hard edge. */
.bar.guess { border-right: 2px dashed var(--line); }
</style>
