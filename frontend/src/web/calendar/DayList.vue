<script setup>
import { computed } from 'vue'
import { StarIcon } from '@lucide/vue'
import LineBadge from '@/components/LineBadge.vue'
import Picture from '@/components/Picture.vue'
import { eventPictures } from '@/app/art.js'
import { useWorkspace } from '@/app/workspace.js'
import { dayGroups, endTime, endWords, kindOf, localClock, timeLeft } from './model.js'
const props = defineProps({ events: { type: Array, required: true }, now: { type: Number, required: true } })
const { marks, openEvent, publicSnapshots } = useWorkspace()
const groups = computed(() => dayGroups(props.events, props.now))
// The day stands beside the group, so only the clock is left to say. What is over has no such day.
function clock({ event, starts, time }, group) {
  const { approximateStart, end, permanent, kind } = event.geometry
  if (kind === 'invalid') return ''
  if (starts) return approximateStart ? '' : `${localClock(time)} 开始`
  if (end == null || permanent) return ''
  return group.day == null ? endWords(event) : endTime(event).endsWith('当日') ? '' : `${localClock(end)} 截止`
}
const about = event => { const mark = marks.markOf(event); return [event.gameName, kindOf(event), mark.done && '已完成', event.stale && '来源待更新'].filter(Boolean).join('，') }
</script>
<template>
  <div class="flex flex-col gap-5 md:gap-4">
    <section v-for="group in groups" :key="group.key" class="grid gap-x-6 gap-y-2 md:grid-cols-[7.5rem_minmax(0,1fr)]">
      <h2 class="flex items-baseline gap-x-2 md:flex-col md:pt-4" :class="group.soon && 'text-now'"><template v-if="group.day"><span class="num text-[1.75rem] leading-none md:text-4xl">{{ group.date }}</span><span class="text-[13.5px]" :class="group.soon ? 'font-semibold' : 'text-muted-foreground font-normal'">{{ [group.note, group.week].filter(Boolean).join('，') }}</span></template><span v-else class="title text-lg">{{ group.title }}</span></h2>
      <ul class="panel overflow-hidden"><li v-for="row in group.rows" :key="row.event.id" class="border-t first:border-t-0"><button type="button" class="hover:bg-muted/60 focus-visible:ring-ring/50 grid w-full grid-cols-[6rem_minmax(0,1fr)] items-center gap-x-3.5 text-left outline-none focus-visible:ring-3 focus-visible:ring-inset sm:grid-cols-[7.5rem_minmax(0,1fr)_auto]" :class="'line-' + row.event.gameId" @click="openEvent(row.event)">
        <span class="bg-muted relative min-h-[4.25rem] self-stretch overflow-hidden max-sm:row-span-2"><Picture :candidates="eventPictures(row.event, publicSnapshots)" class="absolute inset-0 size-full object-cover object-[50%_25%]" :class="marks.markOf(row.event).done && 'opacity-45'" /></span>
        <span class="flex min-w-0 items-center gap-3 py-2 max-sm:pr-3 max-sm:pb-0"><LineBadge :game="row.event.gameId" class="max-sm:hidden" /><span class="min-w-0"><span class="block text-[15px] leading-snug font-semibold [overflow-wrap:anywhere]" :class="marks.markOf(row.event).done && 'text-muted-foreground line-through'"><StarIcon v-if="marks.markOf(row.event).follow" class="mr-1 inline size-3.5 fill-current align-[-1px]" aria-label="已关注" />{{ row.event.name || '未命名活动' }}</span><span class="text-muted-foreground block text-[13px]">{{ about(row.event) }}</span></span></span>
        <span class="max-sm:pb-2 sm:pr-4 sm:text-right"><span class="block font-semibold max-sm:mr-2 max-sm:inline max-sm:text-[13px]">{{ timeLeft(row.event, now) }}</span><span class="text-muted-foreground text-[13px]">{{ clock(row, group) }}</span></span>
      </button></li></ul>
    </section>
  </div>
</template>
