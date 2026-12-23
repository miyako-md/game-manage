<script setup>
import { computed, ref } from 'vue'
import { useElementSize, useMediaQuery } from '@vueuse/core'
import { DAY_MS } from '../../calendar.js'
import Block from '@/components/Block.vue'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import LineBadge from '@/components/LineBadge.vue'
import Picture from '@/components/Picture.vue'
import { eventPictures } from '@/app/art.js'
import { beijingDay, clock, date, dayName, nextReset, startOfDay, week } from '@/app/format.js'
import { gameOf } from '@/app/games.js'
import { gameAddress } from '@/app/router.js'
import { useWorkspace } from '@/app/workspace.js'
import LaneStop from './LaneStop.vue'
import { laneStops, stackLabels, stopWords } from './model.js'

/** The next day or week, one line per game: solid while stamina comes in, broken once nothing more does. */
const props = defineProps({ cards: { type: Array, required: true }, rows: { type: Array, required: true }, snapshots: { type: Object, required: true }, now: { type: Number, required: true }, loading: Boolean })
const emit = defineEmits(['jump'])
const { openEvent } = useWorkspace()
const HOUR = 3600000, LINES = 3, PITCH = 46
const phone = useMediaQuery('(max-width: 767px)'), rail = ref(null), { width: measured } = useElementSize(rail), width = computed(() => measured.value || 560)
const span = ref('day'), isDay = computed(() => span.value === 'day'), length = computed(() => isDay.value ? DAY_MS : 7 * DAY_MS)
const position = time => (time - props.now) / length.value * 100
// Labels are placed by an estimate of their width: Chinese letters are twice as wide as the others.
const wide = (text, size = 13.5) => [...text].reduce((sum, letter) => sum + (letter.charCodeAt(0) > 255 ? size : size * 0.56), 0)
const reset = computed(() => isDay.value ? nextReset(props.now) : null)

const ticks = computed(() => {
  const step = isDay.value ? 4 * HOUR : DAY_MS, midnight = startOfDay(beijingDay(props.now)), marks = []
  for (let time = midnight + (Math.floor((props.now - midnight) / step) + 1) * step; time < props.now + length.value; time += step) marks.push({ time, x: position(time), label: isDay.value ? clock(time).replace(/^0/, '') + (time === reset.value ? ' 刷新' : '') : `${date(time)} ${week(time)}` })
  // “现在” always stands, then the hour the games start a new day; the others only where there is room.
  const from = wide('现在 00:00') + 10, order = [...marks].sort((a, b) => (b.time === reset.value) - (a.time === reset.value))
  const spots = order.map(mark => { const half = wide(mark.label) / 2 + 3, middle = mark.time === reset.value ? Math.max(from + half + 1, Math.min(width.value + 16 - half, mark.x / 100 * width.value)) : mark.x / 100 * width.value; return { left: middle - half, right: middle + half, middle } })
  const [, ...shown] = stackLabels([{ left: 0, right: from }, ...spots], 1)
  order.forEach((mark, index) => { Object.assign(mark, { left: spots[index].middle, shown: shown[index] === 0 && spots[index].right <= width.value + 18 }) })
  return marks
})
/** What stamina says on its line. Only a current reading with a published time gets a place in time. */
function staminaWords({ stamina, expired, outdated, game_id }) {
  if (stamina.state === 'none') return { what: '理智来自森空岛档案', link: true }
  if (outdated || stamina.state === 'old') return { what: `${expired ? '等待重新授权' : '等待更新'}，只显示公开活动` }
  if (stamina.state === 'full') return { x: 0, full: true, when: '已满', what: '不再恢复' }
  if (stamina.state === 'filling' && stamina.at != null) return { x: Math.min(100, position(stamina.at)), when: (stamina.at < props.now + length.value && isDay.value ? '' : dayName(stamina.at, props.now) + ' ') + clock(stamina.at), what: gameOf(game_id).resource + '满' }
  return { what: props.loading && stamina.state === 'unknown' ? '正在读取' : stamina.text }
}
const lines = computed(() => props.cards.map(card => {
  const stops = laneStops(props.rows.filter(row => row.game === card.game_id), { now: props.now, length: length.value, gap: phone.value ? 5 : 2.5 })
  const words = staminaWords(card), most = width.value + 14, size = wide((words.when || '') + words.what) + (words.link ? 90 : 14)
  const left = words.x == null ? 0 : Math.max(-11, Math.min(most - size, words.x / 100 * width.value - size / 2)), events = stops.filter(stop => stop.kind !== 'reset')
  for (const stop of events) {
    Object.assign(stop, stopWords(stop, length.value))
    stop.size = Math.min(phone.value ? 216 : 268, wide(stop.when + stop.what) + (phone.value || stop.rows.length > 1 ? 30 : 76))
    stop.left = Math.max(-11, Math.min(most - stop.size, stop.x / 100 * width.value - 10))
  }
  const [own, ...spots] = stackLabels([{ left, right: left + size }, ...events.map(stop => ({ left: stop.left, right: stop.left + stop.size + 4 }))], LINES)
  events.forEach((stop, index) => { stop.line = spots[index] })
  return { ...card, words: { ...words, left, line: own }, stops, height: (phone.value ? 86 : 92) + PITCH * Math.max(0, ...spots) }
}))
const dateOnly = computed(() => isDay.value ? props.rows.filter(row => row.dayOnly && !row.done && row.group === 'day') : [])
const pick = row => row.event ? openEvent(row.event) : emit('jump', row.id)
</script>
<template>
  <Block :title="isDay ? '未来 24 小时' : '未来 7 天'" plain>
    <template #actions><Tabs v-model="span" class="pointer-coarse:-mt-3 pointer-coarse:-mb-1"><TabsList aria-label="时间线范围"><TabsTrigger v-for="[value, label] in [['day', '24 小时'], ['week', '7 天']]" :key="value" :value="value" class="min-h-7">{{ label }}</TabsTrigger></TabsList></Tabs></template>
    <div class="panel overflow-hidden pt-1 pb-3.5">
      <div ref="rail" class="num text-muted-foreground relative mx-3.5 h-[46px] text-[13.5px] md:mr-6 md:ml-[12.75rem]" aria-hidden="true">
        <span class="text-foreground absolute top-3.5 left-0 font-sans font-semibold whitespace-nowrap">现在 {{ clock(now) }}</span>
        <span v-for="tick in ticks.filter(tick => tick.shown)" :key="tick.time" class="absolute top-3.5 -translate-x-1/2 whitespace-nowrap" :style="{ left: tick.left + 'px' }">{{ tick.label }}</span>
      </div>
      <div v-for="line in lines" :key="line.game_id" class="relative border-t max-md:pt-[52px]" :class="'line-' + line.game_id">
        <a :href="gameAddress(line.game_id)" class="focus-visible:ring-ring/50 absolute top-[5px] left-3.5 flex min-h-11 items-center gap-2.5 rounded-lg outline-none hover:opacity-80 focus-visible:ring-3 md:top-0 md:bottom-0 md:left-[1.125rem] md:w-44"><LineBadge :game="line.game_id" size="lg" class="border-[1.5px] border-[color-mix(in_oklab,var(--line)_45%,var(--border))] max-md:size-[34px]" /><span class="flex items-baseline gap-x-2 leading-snug md:block"><b class="block font-semibold">{{ line.display_name }}</b><span class="text-muted-foreground block text-[13px]"><template v-if="line.expired">授权过期</template><template v-else-if="line.stamina.value != null">{{ gameOf(line.game_id).resource }} <b class="num text-[14.5px]" :class="line.stamina.state !== 'old' && 'text-foreground'">{{ line.stamina.value }}</b> / {{ line.stamina.maximum ?? '—' }}</template><template v-else>{{ line.stamina.state === 'none' ? '还没有接入理智' : line.stamina.text }}</template></span></span></a>
        <div class="relative mx-3.5 md:mr-6 md:ml-[12.75rem]" :style="{ height: line.height + 'px' }">
          <i v-for="tick in ticks" :key="tick.time" class="bg-border absolute inset-y-0 w-px" :style="{ left: tick.x + '%' }" />
          <template v-if="line.words.x != null"><i class="absolute top-8 left-0 h-2 rounded-l-full bg-(--line)" :style="{ width: line.words.x + '%' }" /><i class="absolute top-8 right-0 h-2 opacity-45 [background:repeating-linear-gradient(90deg,var(--line)_0_5px,transparent_5px_11px)]" :style="{ left: line.words.x + '%' }" /></template>
          <i v-else class="bg-track absolute inset-x-0 top-[34px] h-1 rounded-full" />
          <i v-if="reset && !line.stops.some(stop => stop.kind === 'reset' && Math.abs(stop.x - position(reset)) < 2.5)" class="bg-card border-muted-foreground absolute top-9 size-3 -translate-1/2 rounded-full border-[2.5px]" :style="{ left: position(reset) + '%' }" />
          <template v-for="stop in line.stops" :key="stop.kind + stop.rows[0].id">
            <i v-if="stop.line >= 0" class="bg-card absolute top-9 size-3 -translate-1/2 rounded-full border-[2.5px] border-(--line)" :class="stop.kind === 'estimate' && 'border-dashed'" :style="{ left: stop.x + '%' }" />
            <LaneStop v-else :rows="stop.rows" :now="now" :name="line.display_name" class="group absolute top-9 grid size-8 -translate-1/2 place-items-center rounded-full outline-none pointer-coarse:size-11" :style="{ left: stop.x + '%' }" @pick="pick"><i class="bg-card group-focus-visible:ring-ring size-3 rounded-full border-[2.5px] transition-transform group-hover:scale-125 group-focus-visible:ring-3" :class="[stop.kind === 'reset' ? 'border-muted-foreground group-hover:border-foreground' : 'border-(--line)', stop.kind === 'estimate' && 'border-dashed']" /></LaneStop>
          </template>
          <i v-if="line.words.x != null" class="bg-card absolute top-9 size-[22px] -translate-1/2 rounded-full border-[4.5px] shadow-md" :class="line.words.full ? 'border-now' : 'border-(--line)'" :style="{ left: line.words.x + '%' }" />
          <p class="text-muted-foreground absolute text-[13.5px] whitespace-nowrap max-md:text-[12.5px]" :style="{ left: line.words.left + 'px', top: 54 + line.words.line * PITCH + 'px' }"><b v-if="line.words.when" class="num text-foreground mr-1.5 text-[15px]">{{ line.words.when }}</b>{{ line.words.what }}<a v-if="line.words.link" href="#/accounts?focus=skland" class="text-foreground focus-visible:ring-ring/50 ml-2 rounded-sm font-medium underline underline-offset-4 outline-none focus-visible:ring-3">连接森空岛</a></p>
          <LaneStop v-for="stop in line.stops.filter(stop => stop.line >= 0)" :key="'label-' + stop.rows[0].id" :rows="stop.rows" :now="now" class="bg-muted text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 absolute flex min-h-9 items-center rounded-lg border py-0.5 pr-2.5 pl-1 text-[13.5px] outline-none hover:border-(--line) focus-visible:ring-3 max-md:pl-2 max-md:text-[12.5px] pointer-coarse:min-h-11" :class="[stop.rows.length > 1 && 'pl-2.5', stop.kind === 'estimate' && 'border-dashed']" :style="{ left: stop.left + 'px', maxWidth: stop.size + 'px', top: 47 + stop.line * PITCH + 'px' }" @pick="pick"><Picture v-if="stop.rows.length === 1" :candidates="eventPictures(stop.rows[0].event, snapshots)" class="mr-[7px] h-[22px] w-[38px] shrink-0 rounded-[4px] object-cover object-[50%_25%] max-md:hidden" /><span class="sr-only">{{ line.display_name }}，</span><b class="num text-foreground mr-1.5 shrink-0 text-[15px]">{{ stop.when }}</b><span class="truncate">{{ stop.what }}</span></LaneStop>
        </div>
      </div>
      <p class="text-muted-foreground flex flex-wrap items-center gap-x-6 gap-y-1.5 border-t px-3.5 pt-3 text-[13px] md:px-5"><span class="flex items-center gap-2"><i class="bg-muted-foreground h-1.5 w-[26px] rounded-full" />体力恢复中</span><span class="flex items-center gap-2"><i class="h-1.5 w-[26px] [background:repeating-linear-gradient(90deg,var(--muted-foreground)_0_5px,transparent_5px_10px)]" />已满，不再恢复</span><button v-if="dateOnly.length" type="button" class="hover:text-foreground focus-visible:ring-ring/50 rounded-sm text-left underline underline-offset-4 outline-none focus-visible:ring-3 pointer-coarse:-my-3 pointer-coarse:min-h-11" @click="emit('jump', dateOnly[0].id)">另有 {{ dateOnly.length }} 项{{ dayName(now, now) }}结束，时刻未公布</button></p>
    </div>
  </Block>
</template>
