<script setup>
import { computed } from 'vue'
import { StarIcon } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import LineBadge from '@/components/LineBadge.vue'
import { useWorkspace } from '@/app/workspace.js'
import { until } from '@/app/format.js'
import { dayGroups, endLabel, endTime, localClock } from './model.js'
const props = defineProps({ events: { type: Array, required: true }, now: { type: Number, required: true } })
const { marks, openEvent } = useWorkspace()
const groups = computed(() => dayGroups(props.events, props.now))
const large = ({ event, starts, time }) => starts ? event.geometry.approximateStart ? '开始' : localClock(time) : event.geometry.permanent || event.geometry.end == null ? endLabel(event) : endTime(event).includes('当日') ? '当日' : localClock(event.geometry.end)
const small = ({ event, starts, time }) => time == null || event.geometry.permanent ? event.status : `${until(starts ? time : event.geometry.end, props.now)}${starts ? '开始' : '结束'}`
</script>
<template>
  <div class="flex flex-col gap-6">
    <section v-for="group in groups" :key="group.key" class="border-foreground border-t-2 pt-2">
      <h2 class="flex items-baseline gap-2 py-1 font-semibold" :class="group.soon && 'text-now'">{{ group.title }}<span v-if="group.note">{{ group.note }}</span><span class="text-muted-foreground text-[13px] font-normal">{{ group.rows.length }} 项</span></h2>
      <ul><li v-for="row in group.rows" :key="row.event.id" class="border-b"><button type="button" class="hover:bg-muted/60 focus-visible:ring-ring/50 grid min-h-14 w-full grid-cols-[1.5rem_minmax(0,1fr)_auto] items-center gap-3 py-2 text-left outline-none focus-visible:ring-3" @click="openEvent(row.event)">
        <LineBadge :game="row.event.gameId" />
        <span class="min-w-0"><span class="flex items-center gap-1.5 font-medium" :class="marks.markOf(row.event).done && 'text-muted-foreground line-through'"><StarIcon v-if="marks.markOf(row.event).follow" class="size-3.5 shrink-0 fill-current" aria-label="已关注" /><span class="[overflow-wrap:anywhere]">{{ row.event.name || '未命名活动' }}</span></span><span class="text-muted-foreground text-[13px]">{{ row.event.gameName }} · {{ row.event.category }}{{ marks.markOf(row.event).done ? ' · 已完成' : '' }}{{ row.event.stale ? ' · 来源待更新' : '' }}<Badge v-if="row.event.estimated" variant="outline" class="ml-1.5 border-dashed">预计</Badge></span></span>
        <span class="text-right"><span class="block font-medium">{{ large(row) }}</span><span class="text-muted-foreground text-[13px]">{{ small(row) }}</span></span>
      </button></li></ul>
    </section>
  </div>
</template>
