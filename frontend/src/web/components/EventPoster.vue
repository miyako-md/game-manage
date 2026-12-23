<script setup>
import { computed } from 'vue'
import { StarIcon } from '@lucide/vue'
import { DAY_MS, isEstimatedEnd } from '../../calendar.js'
import { eventArtwork } from '../../event-artwork.js'
import { eventStandIn, heroArt } from '@/app/art.js'
import { until } from '@/app/format.js'
import { gameOf } from '@/app/games.js'
import LineBadge from './LineBadge.vue'
import Meter from './Meter.vue'
import Picture from './Picture.vue'

/** One event as its poster. `start`, `end` and `when` come from the page, which decides the time zone and the wording. */
const props = defineProps({ event: { type: Object, required: true }, snapshots: { type: Object, default: () => ({}) }, now: { type: Number, required: true }, start: Number, end: Number, when: { type: String, default: '' }, big: Boolean, mark: { type: Object, default: () => ({}) } })
defineEmits(['open'])
const estimated = computed(() => isEstimatedEnd(props.event)), upcoming = computed(() => props.start != null && props.start > props.now), over = computed(() => props.end != null && props.end <= props.now)
// A deadline that was never published gets no countdown.
const tag = computed(() => upcoming.value ? `${until(props.start, props.now)}开始` : props.event.permanent ? '永久开放' : props.end == null ? '截止未公布' : over.value ? '已结束' : `${estimated.value ? '预计' : ''}剩 ${until(props.end, props.now).replace(/后$/, '')}`)
const hot = computed(() => !upcoming.value && !over.value && !estimated.value && !props.event.permanent && props.end != null && props.end - props.now < 2 * DAY_MS)
const share = computed(() => upcoming.value || props.start == null || props.end == null || props.end <= props.start ? null : Math.min(100, (props.now - props.start) / (props.end - props.start) * 100))
</script>
<template>
  <button type="button" class="panel group/poster focus-visible:ring-ring/50 relative flex w-full overflow-hidden text-left outline-none focus-visible:ring-3" :class="['line-' + event.gameId, big ? 'flex-col' : 'sm:flex-col', mark.done && 'opacity-60']" @click="$emit('open', event)">
    <span class="bg-muted relative block overflow-hidden" :class="big ? 'aspect-video min-h-0 w-full flex-auto' : 'w-[42%] shrink-0 sm:aspect-video sm:w-full'">
      <Picture :candidates="[...eventArtwork(event, snapshots), eventStandIn(event), heroArt(event.gameId)]" class="absolute inset-0 size-full object-cover object-[50%_25%] transition-transform duration-500 group-hover/poster:scale-[1.04]" />
      <span class="absolute top-2 right-2 rounded-full px-2.5 py-0.5 text-[13px] font-semibold text-white md:top-3 md:right-3" :class="[hot ? 'bg-[#c42b1c]' : 'bg-black/75', big && 'md:px-3.5 md:py-1 md:text-base']">{{ tag }}</span>
    </span>
    <span class="flex min-w-0 flex-1 gap-3 px-3.5 pt-2.5 pb-4" :class="big ? 'flex-none md:px-5 md:pt-4 md:pb-5' : 'sm:px-4 sm:pt-3 sm:pb-4'">
      <LineBadge :game="event.gameId" size="md" class="mt-0.5" :class="!big && 'max-sm:hidden'" />
      <span class="min-w-0"><span class="block leading-snug font-semibold [overflow-wrap:anywhere]" :class="[big ? 'title text-lg md:text-2xl' : 'line-clamp-2 text-[15px]', mark.done && 'line-through']"><StarIcon v-if="mark.follow" class="mr-1 inline size-3.5 fill-current align-[-1px]" aria-label="已关注" />{{ event.name || '未命名活动' }}</span><span class="text-muted-foreground mt-0.5 block text-[13px]"><span class="sr-only">{{ gameOf(event.gameId)?.display_name }}，</span>{{ [event.category || '限时活动', when, event.stale && '来源待更新', mark.done && '已完成'].filter(Boolean).join('，') }}</span></span>
    </span>
    <Meter v-if="share != null && !over" class="absolute inset-x-0 bottom-0 h-1 rounded-none" :value="share" :max="100" :game="event.gameId" label="已经过去的时间" aria-hidden="true" />
  </button>
</template>
