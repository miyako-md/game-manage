<script setup>
import { computed } from 'vue'
import { ArrowRightIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import EventPoster from '@/components/EventPoster.vue'
import { calendarAddress } from '@/app/router.js'
import { useGame } from '../use-game.js'
import { runningEvents } from './model.js'
/** Posters of what runs in this game now, soonest end first. The rest is in the calendar. */
// The fourth only stands on a large screen.
const LIMIT = 4
const { id, now, openEvent, workspace } = useGame(), { allEvents, publicSnapshots, marks, calendarLoading } = workspace
const running = computed(() => runningEvents(allEvents.value, id, marks, now.value)), known = computed(() => Array.isArray(publicSnapshots.value[id]?.events?.payload))
</script>
<template>
  <Block title="进行中的活动" plain>
    <template #actions><Button as="a" variant="ghost" size="sm" class="-my-1.5" :href="calendarAddress(id)">{{ running.length > 3 ? `全部 ${running.length} 个` : '活动日历' }}<ArrowRightIcon data-icon="inline-end" /></Button></template>
    <p v-if="!running.length" class="panel text-muted-foreground px-4 py-5">{{ known ? '现在没有进行中的活动。' : calendarLoading ? '正在读取活动' : '还没有读到活动，可以到活动日历看看。' }}</p>
    <div v-else class="grid gap-3 sm:grid-cols-3 md:gap-[18px]" :class="running.length >= LIMIT && '3xl:grid-cols-4'"><EventPoster v-for="(row, index) in running.slice(0, LIMIT)" :key="row.event.key" :class="index === 3 && 'max-3xl:hidden'" :event="row.event" :snapshots="publicSnapshots" :now="now" :start="row.start" :end="row.end" :when="row.when" :mark="marks.markOf(row.event)" @open="openEvent" /></div>
  </Block>
</template>
