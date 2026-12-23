<script setup>
import { computed, ref } from 'vue'
import { useMediaQuery } from '@vueuse/core'
import { DAY_MS } from '../../calendar.js'
import Block from '@/components/Block.vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import LineBadge from '@/components/LineBadge.vue'
import { beijingDay, clock, date, dayName, startOfDay, week } from '@/app/format.js'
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
  // Until it is full the line is solid: stamina is coming in. After that nothing more does.
  const { stamina } = card, until = card.outdated ? null : stamina.state === 'full' ? 0 : stamina.state === 'filling' && stamina.at != null ? Math.min(100, position(stamina.at)) : null
  return { ...card, stops, until }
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
</script>
<template>
  <Block :title="span === 'day' ? '未来 24 小时' : '未来 7 天'" :note="title" plain>
    <template #actions><Tabs v-model="span"><TabsList aria-label="时间线范围"><TabsTrigger v-for="[value, label] in [['day', '24 小时'], ['week', '7 天']]" :key="value" :value="value" class="px-3">{{ label }}</TabsTrigger></TabsList></Tabs></template>
    <div class="panel pb-3">
      <div class="text-muted-foreground relative mx-4 h-10 text-xs md:mr-6 md:ml-[12.5rem]" aria-hidden="true">
        <span class="text-foreground absolute top-3 left-0 font-semibold">现在 {{ clock(now) }}</span>
        <span v-for="(tick, index) in ticks" :key="tick.time" class="absolute top-3 -translate-x-1/2 whitespace-nowrap" :class="[(tick.x < 14 || tick.x > 97) && 'invisible', tick.x < 30 && 'max-md:hidden', index % 2 && 'max-md:hidden']" :style="{ left: tick.x + '%' }">{{ tick.label }}</span>
      </div>
      <div v-for="line in lines" :key="line.game_id" class="border-t md:grid md:grid-cols-[12.5rem_minmax(0,1fr)]" :class="'line-' + line.game_id">
        <a :href="gameAddress(line.game_id)" class="focus-visible:ring-ring/50 flex items-center gap-3 px-4 pt-3 outline-none focus-visible:ring-3 focus-visible:ring-inset md:py-0"><LineBadge :game="line.game_id" size="lg" class="max-md:size-8" /><span class="flex items-baseline gap-x-2 md:block"><span class="block font-semibold">{{ line.display_name }}</span><span class="text-muted-foreground block text-[13px]"><template v-if="line.expired">授权过期</template><template v-else-if="line.stamina.value != null">{{ gameOf(line.game_id).resource }} <b class="font-semibold" :class="line.stamina.state !== 'old' && 'text-foreground'">{{ line.stamina.value }}</b> / {{ line.stamina.maximum ?? '—' }}</template><template v-else>{{ line.stamina.text }}</template></span></span></a>
        <div class="relative mx-4 h-[4.75rem] md:mr-6 md:ml-0 md:h-[5.25rem]">
          <i v-for="tick in ticks" :key="tick.time" class="bg-border absolute inset-y-0 w-px" :style="{ left: tick.x + '%' }" />
          <template v-if="line.until != null"><i class="absolute top-7 left-0 h-2 rounded-full bg-(--line)" :style="{ width: line.until + '%' }" /><i class="absolute top-7 right-0 h-2 opacity-45 [background:repeating-linear-gradient(90deg,var(--line)_0_6px,transparent_6px_13px)]" :style="{ left: line.until + '%' }" /></template>
          <i v-else class="bg-track absolute inset-x-0 top-[1.875rem] h-1 rounded-full" />
          <span v-if="line.outdated" class="text-muted-foreground absolute top-0.5 left-2 text-xs md:text-[13px]">{{ line.expired ? '等待重新授权' : '等待更新' }}，只显示公开活动</span>
          <template v-for="stop in line.stops" :key="stop.rows[0].id">
            <span v-if="stop.labelled && !(line.outdated && stop.x < 28)" aria-hidden="true" class="pointer-events-none absolute top-[2.9rem] text-[13px] leading-tight whitespace-nowrap max-md:text-xs" :class="stop.x < 10 ? '' : stop.x > 80 ? '-translate-x-3/4' : '-translate-x-1/2'" :style="{ left: `max(${stop.x}%, 0px)` }"><b class="font-semibold">{{ caption(stop)[0] }}</b> <span class="text-muted-foreground">{{ caption(stop)[1] }}</span></span>
            <Tooltip v-if="stop.rows.length === 1">
              <TooltipTrigger as-child><button type="button" class="group absolute top-8 flex size-8 -translate-1/2 items-center justify-center rounded-full outline-none" :style="{ left: stop.x + '%' }" :aria-label="`${line.display_name}，${stopText(stop.rows[0], now)}，跳到时刻表`" @click="emit('jump', stop.rows[0].id)"><i class="bg-card group-focus-visible:ring-ring rounded-full ring-offset-1 transition-transform group-hover:scale-115 group-focus-visible:ring-3" :class="[stop.rows[0].kind === '体力' ? 'size-5 border-4' : 'size-3.5 border-[3px]', stop.rows[0].group === 'now' ? 'border-now' : stop.rows[0].kind === '体力' ? 'border-(--line)' : 'border-foreground', stop.rows[0].estimated && 'border-dashed']" /></button></TooltipTrigger>
              <TooltipContent>{{ stopText(stop.rows[0], now) }}</TooltipContent>
            </Tooltip>
            <DropdownMenu v-else>
              <DropdownMenuTrigger as-child><button type="button" class="group absolute top-8 flex size-8 -translate-1/2 items-center justify-center rounded-full outline-none" :style="{ left: stop.x + '%' }" :aria-label="`${line.display_name}，这里有 ${stop.rows.length} 项，展开`"><i class="bg-foreground text-background group-focus-visible:ring-ring flex size-5 items-center justify-center rounded-full text-[11px] leading-none font-semibold not-italic group-focus-visible:ring-3">{{ stop.rows.length }}</i></button></DropdownMenuTrigger>
              <DropdownMenuContent class="w-auto max-w-[min(24rem,90vw)]"><DropdownMenuGroup><DropdownMenuItem v-for="row in stop.rows" :key="row.id" @select="emit('jump', row.id)">{{ stopText(row, now) }}</DropdownMenuItem></DropdownMenuGroup></DropdownMenuContent>
            </DropdownMenu>
          </template>
        </div>
      </div>
      <p class="text-muted-foreground flex flex-wrap gap-x-6 gap-y-1 border-t px-4 pt-3 text-[13px]"><span class="flex items-center gap-2"><i class="bg-muted-foreground h-1.5 w-7 rounded-full" />体力恢复中</span><span class="flex items-center gap-2"><i class="h-1.5 w-7 opacity-70 [background:repeating-linear-gradient(90deg,var(--muted-foreground)_0_5px,transparent_5px_10px)]" />已满，不再恢复</span><span v-if="dateOnly">另有 {{ dateOnly }} 项{{ dayName(now, now) }}结束但时刻未公布，见时刻表</span></p>
    </div>
  </Block>
</template>
