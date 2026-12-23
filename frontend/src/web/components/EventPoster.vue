<script setup>
import { computed } from 'vue'
import { StarIcon } from '@lucide/vue'
import { DAY_MS, isEstimatedEnd } from '../../calendar.js'
import { gameOf } from '@/app/games.js'
import { kindOf, timeLeft, withGeometry } from '@/calendar/model.js'
import EventPicture from './EventPicture.vue'
import LineBadge from './LineBadge.vue'
import Meter from './Meter.vue'

/** One event as its poster. `start`, `end` and `when` come from the page, which decides the time zone and the wording. */
const props = defineProps({ event: { type: Object, required: true }, snapshots: { type: Object, default: () => ({}) }, now: { type: Number, required: true }, start: Number, end: Number, when: { type: String, default: '' }, big: Boolean, mark: { type: Object, default: () => ({}) } })
defineEmits(['open'])
const estimated = computed(() => isEstimatedEnd(props.event)), upcoming = computed(() => props.start != null && props.start > props.now), over = computed(() => props.end != null && props.end <= props.now)
// The schedule's own words, so both say the same: no countdown to a deadline never published, no hours when only the day is known.
const shaped = computed(() => props.event.geometry ? props.event : withGeometry(props.event, { start: props.now, end: props.now + DAY_MS }, props.now))
const tag = computed(() => upcoming.value || props.end != null ? timeLeft(shaped.value, props.now).replace('，开始时间未公布', '') : props.event.permanent ? '永久开放' : '截止未公布')
const hot = computed(() => !upcoming.value && !over.value && !estimated.value && !props.event.permanent && props.end != null && props.end - props.now < 2 * DAY_MS)
const share = computed(() => upcoming.value || props.start == null || props.end == null || props.end <= props.start ? null : Math.min(100, (props.now - props.start) / (props.end - props.start) * 100))
</script>
<template>
  <button type="button" class="panel group/poster focus-visible:ring-ring/50 relative flex w-full overflow-hidden text-left outline-none focus-visible:ring-3" :class="['line-' + event.gameId, big ? 'flex-col' : 'sm:flex-col', mark.done && 'opacity-60']" @click="$emit('open', event)">
    <span class="bg-muted relative block overflow-hidden" :class="big ? 'aspect-video min-h-0 w-full flex-auto' : 'w-[42%] shrink-0 sm:aspect-video sm:w-full'">
      <EventPicture :event="event" :snapshots="snapshots" />
      <span class="absolute top-2 right-2 rounded-full px-2.5 py-0.5 text-[13px] font-semibold text-white md:top-3 md:right-3" :class="[hot ? 'bg-[#c42b1c]' : 'bg-black/75', big && 'md:px-3.5 md:py-1 md:text-base']">{{ tag }}</span>
    </span>
    <span class="flex min-w-0 flex-1 gap-3 px-3.5 pt-2.5 pb-4" :class="big ? 'flex-none md:px-5 md:pt-4 md:pb-5' : 'sm:px-4 sm:pt-3 sm:pb-4'">
      <LineBadge :game="event.gameId" size="md" class="mt-0.5" :class="!big && 'max-sm:hidden'" />
      <span class="min-w-0"><span class="block leading-snug font-semibold [overflow-wrap:anywhere]" :class="[big ? 'title text-lg md:text-2xl' : 'line-clamp-2 text-[15px]', mark.done && 'line-through']"><StarIcon v-if="mark.follow" class="mr-1 inline size-3.5 fill-current align-[-1px]" aria-label="已关注" />{{ event.name || '未命名活动' }}</span><span class="text-muted-foreground mt-0.5 block text-[13px]"><span class="sr-only">{{ gameOf(event.gameId)?.display_name }}，</span>{{ kindOf(event) }}<template v-for="part in [when, event.stale && '来源待更新', mark.done && '已完成'].filter(Boolean)" :key="part">，<span class="inline-block">{{ part }}</span></template></span></span>
    </span>
    <Meter v-if="share != null && !over" class="absolute inset-x-0 bottom-0 h-1 rounded-none" :value="share" :max="100" :game="event.gameId" label="已经过去的时间" aria-hidden="true" />
  </button>
</template>
