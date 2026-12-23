<script setup>
import { computed } from 'vue'
import { ArrowRightIcon } from '@lucide/vue'
import { parseBeijingTime } from '../../calendar.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import EventPoster from '@/components/EventPoster.vue'
import { clock, dayName } from '@/app/format.js'
import { useWorkspace } from '@/app/workspace.js'
import { endingSoon } from './model.js'
/** The posters of what ends first. The rest is in the calendar. */
const props = defineProps({ events: { type: Array, required: true }, snapshots: { type: Object, required: true }, now: { type: Number, required: true }, loading: Boolean })
const { openEvent, marks } = useWorkspace()
const rows = computed(() => props.events.filter(event => !event.upcoming && !event.done && event.at != null).slice(0, 7)), many = computed(() => rows.value.length > 2)
// A large screen has room for one more column, which seven posters fill.
const wide = computed(() => rows.value.length === 7)
const note = computed(() => { const sure = endingSoon(props.events, props.now).length, maybe = endingSoon(props.events, props.now, true).length; return [sure && `3 天内 ${sure} 个`, maybe && `另有 ${maybe} 个预计 3 天内结束`].filter(Boolean).join('，') })
const when = event => `${event.estimated ? '预计 ' : ''}${event.dayOnly ? `${dayName(event.day, props.now)}截止，时刻未公布` : `${dayName(event.at, props.now)} ${clock(event.at)} 截止`}`
</script>
<template>
  <Block title="快截止的活动" :note="note" plain>
    <template #actions><Button as="a" variant="ghost" size="sm" href="#/calendar" class="text-muted-foreground hover:text-foreground pointer-coarse:-my-1.5">全部活动<ArrowRightIcon data-icon="inline-end" /></Button></template>
    <p v-if="!rows.length" class="panel text-muted-foreground px-4 py-5">{{ loading ? '正在读取' : '没有知道截止时间的活动。' }}</p>
    <div class="grid gap-3.5 md:gap-[18px]" :class="[many ? 'sm:grid-cols-2 lg:grid-cols-[1.95fr_1fr_1fr]' : 'sm:grid-cols-2', wide && '3xl:grid-cols-[1.95fr_1fr_1fr_1fr]']"><EventPoster v-for="(event, index) in rows" :key="event.key" :event="event" :snapshots="snapshots" :now="now" :start="parseBeijingTime(event.start_at || event.start_date)" :end="event.at" :when="when(event)" :mark="marks.markOf(event)" :big="!index && many" :class="[!index && many && 'sm:col-span-2 lg:col-span-1 lg:row-span-2', index > 4 && (wide ? 'max-3xl:hidden' : 'hidden')]" @open="openEvent" /></div>
  </Block>
</template>
