<script setup>
import { computed, ref } from 'vue'
import { useMediaQuery } from '@vueuse/core'
import { DAY_MS } from '../../calendar.js'
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import LineBadge from '@/components/LineBadge.vue'
import { beijingDay, clock, date, dayName, longDate, startOfDay, week } from '@/app/format.js'
import { gameOf } from '@/app/games.js'
import { gameAddress } from '@/app/router.js'
import { endingSoon, stopText } from './model.js'

/** The next day or week as a line map: one line per game, one stop per time. */
const props = defineProps({ cards: { type: Array, required: true }, rows: { type: Array, required: true }, events: { type: Array, required: true }, now: { type: Number, required: true }, loading: Boolean })
const emit = defineEmits(['jump'])
const phone = useMediaQuery('(max-width: 767px)')
const span = ref('day')
const length = computed(() => span.value === 'day' ? DAY_MS : 7 * DAY_MS)
const position = time => (time - props.now) / length.value * 100
const ticks = computed(() => {
  const day = span.value === 'day', step = day ? 3 * 3600000 : DAY_MS, marks = []
  const midnight = startOfDay(beijingDay(props.now))
  for (let time = midnight + (Math.floor((props.now - midnight) / step) + 1) * step; time < props.now + length.value; time += step) marks.push({ time, x: position(time), label: day ? clock(time) : `${date(time)} ${week(time)}` })
  return marks
})
const lines = computed(() => props.cards.map(card => {
  // Stops that would overlap become one numbered stop.
  const gap = phone.value ? 7 : 2.2, stops = []
  const rows = props.rows.filter(row => row.game === card.game_id && !row.done && (row.group === 'now' || row.at > props.now && row.at < props.now + length.value) && !(span.value === 'day' && row.dayOnly))
  for (const row of rows.sort((a, b) => (a.at ?? 0) - (b.at ?? 0))) {
    const x = row.group === 'now' ? 0 : position(row.at), last = stops.at(-1)
    if (last && x - last.x < gap) last.rows.push(row)
    else stops.push({ x, rows: [row] })
  }
  let labelled = -99
  for (const stop of stops) if (stop.x - labelled > 13 && stop.x < 88) { stop.labelled = true; labelled = stop.x }
  return { ...card, stops }
}))
const dateOnly = computed(() => span.value === 'day' ? props.rows.filter(row => row.dayOnly && !row.done && row.group === 'day').length : 0)
const caption = stop => {
  const [row] = stop.rows
  return [row.group === 'now' ? '现在' : span.value === 'day' ? clock(row.at) : date(row.at), stop.rows.length > 1 ? `${stop.rows.length} 项` : row.group === 'now' ? '已满' : row.kind === '体力' ? '回满' : row.ends ? '结束' : row.starts ? '开始' : '重置']
}
const open = computed(() => props.rows.filter(row => !row.done && ['now', 'day'].includes(row.group) && !row.event).length)
const soon = computed(() => endingSoon(props.events, props.now)), maybe = computed(() => endingSoon(props.events, props.now, true))
const title = computed(() => {
  if (!props.rows.length) return props.loading ? '正在读取' : '还没有可以排进时刻表的数据'
  const ending = [soon.value.length && `${soon.value.length} 个活动 3 天内结束`, maybe.value.length && `${maybe.value.length} 个预计 3 天内结束`].filter(Boolean)
  return [open.value ? `24 小时内还有 ${open.value} 件事` : '24 小时内没有待办', ...ending].join('，')
})
const next = computed(() => props.rows.filter(row => !row.done && row.at > props.now && !row.dayOnly && row.group !== 'pending').sort((a, b) => a.at - b.at)[0])
</script>
<template>
  <section class="board bg-board text-board-foreground dark:border-border rounded-lg dark:border" aria-label="线路图">
    <div class="flex flex-wrap items-end justify-between gap-4 px-5 pt-5 md:px-7 md:pt-6">
      <div class="min-w-0"><p class="text-board-muted">{{ longDate(now) }}</p><h1 class="mt-1 text-2xl leading-tight font-semibold md:text-[2rem]">{{ title }}</h1><p v-if="next" class="text-board-muted mt-2">最近的时间点：{{ next.game ? gameOf(next.game).display_name : '我的待办' }}，{{ stopText(next, now) }}</p></div>
      <Tabs v-model="span"><TabsList class="bg-board-line" aria-label="线路图范围"><TabsTrigger v-for="[value, label] in [['day', '24 小时'], ['week', '7 天']]" :key="value" :value="value" class="text-board-muted hover:text-board-foreground data-active:text-foreground dark:text-board-muted px-3">{{ label }}</TabsTrigger></TabsList></Tabs>
    </div>
    <div class="px-5 pt-6 pb-5 md:px-7">
      <div class="grid grid-cols-[1.5rem_1fr] gap-x-3 sm:grid-cols-[6.5rem_1fr] sm:gap-x-5">
        <template v-for="(line, index) in lines" :key="line.game_id">
          <a :href="gameAddress(line.game_id)" class="focus-visible:ring-board-foreground/60 flex h-16 items-end gap-2 rounded-sm pb-1.5 font-medium outline-none focus-visible:ring-3" :aria-label="line.display_name"><LineBadge :game="line.game_id" /><span class="hidden pb-0.5 sm:inline">{{ line.display_name }}</span></a>
          <div class="relative h-16" :class="'line-' + line.game_id">
            <i v-for="tick in ticks" :key="tick.time" class="bg-board-line absolute inset-y-0 w-px" :style="{ left: tick.x + '%' }" />
            <i class="bg-now absolute left-0 w-0.5" :class="index === 0 ? 'top-2 bottom-0' : 'inset-y-0'" />
            <span class="absolute inset-x-0 bottom-4 h-1 rounded-r-[2px]" :class="line.outdated ? 'opacity-60 [background:repeating-linear-gradient(90deg,var(--line)_0_10px,transparent_10px_16px)]' : 'bg-(--line)'" />
            <span v-if="line.outdated" class="text-board-muted absolute bottom-8 left-2 text-xs leading-tight md:text-[13px]">{{ line.expired ? '等待重新授权' : '等待更新' }}，只显示公开活动</span>
            <template v-for="stop in line.stops" :key="stop.rows[0].id">
              <span v-if="stop.labelled && !(line.outdated && stop.x < 28)" aria-hidden="true" class="pointer-events-none absolute bottom-8 hidden text-[13px] leading-tight whitespace-nowrap md:block" :style="{ left: `calc(${stop.x}% + ${stop.x < 1 ? 8 : -5}px)` }"><b class="font-semibold">{{ caption(stop)[0] }}</b> <span class="text-board-muted">{{ caption(stop)[1] }}</span></span>
              <Tooltip v-if="stop.rows.length === 1">
                <TooltipTrigger as-child><button type="button" class="group absolute bottom-[18px] flex size-8 -translate-x-1/2 translate-y-1/2 items-center justify-center rounded-full outline-none" :style="{ left: stop.x + '%' }" :aria-label="`${line.display_name}，${stopText(stop.rows[0], now)}，跳到时刻表`" @click="emit('jump', stop.rows[0].id)"><i class="ring-board group-focus-visible:ring-board-foreground size-3.5 rounded-full border-[3px] border-(--line) ring-2 transition-transform group-hover:scale-125" :class="[stop.rows[0].group === 'now' ? 'bg-(--line)' : 'bg-board-foreground', stop.rows[0].estimated && 'border-dashed']" /></button></TooltipTrigger>
                <TooltipContent>{{ stopText(stop.rows[0], now) }}</TooltipContent>
              </Tooltip>
              <DropdownMenu v-else>
                <DropdownMenuTrigger as-child><button type="button" class="group absolute bottom-[18px] flex size-8 -translate-x-1/2 translate-y-1/2 items-center justify-center rounded-full outline-none" :style="{ left: stop.x + '%' }" :aria-label="`${line.display_name}，这里有 ${stop.rows.length} 项，展开`"><i class="bg-board-foreground text-board ring-board group-focus-visible:ring-board-foreground flex size-5 items-center justify-center rounded-full border-[3px] border-(--line) text-[11px] leading-none font-semibold not-italic ring-2">{{ stop.rows.length }}</i></button></DropdownMenuTrigger>
                <DropdownMenuContent class="w-auto max-w-[min(24rem,90vw)]"><DropdownMenuGroup><DropdownMenuItem v-for="row in stop.rows" :key="row.id" @select="emit('jump', row.id)">{{ stopText(row, now) }}</DropdownMenuItem></DropdownMenuGroup></DropdownMenuContent>
              </DropdownMenu>
            </template>
          </div>
        </template>
        <span />
        <div class="text-board-muted relative h-6 text-xs" aria-hidden="true">
          <span class="text-now absolute top-1 left-0 font-semibold">{{ clock(now) }}</span>
          <span v-for="(tick, index) in ticks" :key="tick.time" class="absolute top-1 -translate-x-1/2 whitespace-nowrap" :class="[(tick.x < 7 || tick.x > 97) && 'invisible', tick.x < 22 && 'max-md:hidden', index % 2 && 'max-md:hidden']" :style="{ left: tick.x + '%' }">{{ tick.label }}</span>
        </div>
      </div>
      <p v-if="dateOnly" class="text-board-muted mt-3 text-[13px]">另有 {{ dateOnly }} 项{{ dayName(now, now) }}结束但时刻未公布，见下方时刻表。</p>
    </div>
  </section>
</template>
