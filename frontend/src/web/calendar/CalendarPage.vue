<script setup>
import { computed, ref, watch } from 'vue'
import { BellIcon, ChevronLeftIcon, ChevronRightIcon, DownloadIcon, LinkIcon, StarIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { formatBrowserDateTime, shiftBrowserCalendarAnchor } from '../../calendar.js'
import { categoryOptions } from '../../calendar-tools.js'
import { requestJson } from '../../http-client.js'
import { readView, saveView } from '../../workspace-view.js'
import { Button } from '@/components/ui/button'
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyTitle } from '@/components/ui/empty'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import EventPoster from '@/components/EventPoster.vue'
import LineBadge from '@/components/LineBadge.vue'
import Notice from '@/components/Notice.vue'
import SourceStatus from '@/components/SourceStatus.vue'
import { GAMES } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import DayList from './DayList.vue'
import Timeline from './Timeline.vue'
import VersionNotes from './VersionNotes.vue'
import { MODES, calendarEvents, calendarRange, countEvents, downloadCalendar, emptyReason, endTime, feedStates, localDay, withGeometry, zoneName } from './model.js'

const { route, user, now, marks, allEvents, openEvent, publicSnapshots, publicErrors, calendarLoading: loading, replaceQuery, openedKey, openedEvent, closeEvent } = useWorkspace()

// The view is kept in the browser and shared with the current site. A game in the address goes first.
const saved = readView(user.value, 'calendar') || {}, linked = !!route.value.game && route.value.game !== saved.game
// `list` is the current site's own switch between its two views; the posters are this page's.
const VIEWS = [['poster', '海报'], ['chart', '时间轴'], ['list', '列表']]
const view = ref(VIEWS.some(([id]) => id === saved.view) ? saved.view : 'poster'), list = computed(() => view.value === 'chart' ? false : view.value === 'list' ? true : saved.list === true)
const mode = ref(MODES.some(([id]) => id === saved.mode) ? saved.mode : 'version'), anchor = ref(now.value)
const game = ref(route.value.game || GAMES.find(row => row.game_id === saved.game)?.game_id || '')
const category = ref(!linked && categoryOptions.some(option => option.value === saved.category) ? saved.category : '')
const followed = ref(!linked && saved.followed === true), hideDone = ref(!linked && saved.hide === true)
watch([view, mode, game, category, followed, hideDone], ([view, mode, game, category, followed, hide]) => saveView(user.value, 'calendar', { list: list.value, view, mode, game, category, followed, hide }))
watch(() => route.value.game, value => { if (route.value.page === 'calendar') game.value = value })
function pickGame(value) { game.value = value === 'all' ? '' : value; replaceQuery({ game: game.value }) }
const filtered = computed(() => !!(category.value || followed.value || hideDone.value))
function clearFilters() { category.value = ''; followed.value = hideDone.value = false }

const collected = computed(() => calendarEvents({ mode: mode.value, games: GAMES, snapshots: publicSnapshots.value, all: allEvents.value, game: game.value, now: now.value }))
const matching = computed(() => collected.value.filter(event => (!category.value || event.type === category.value) && (!followed.value || marks.markOf(event).follow) && (!hideDone.value || !marks.markOf(event).done)))
const range = computed(() => calendarRange(mode.value, anchor.value, matching.value, now.value))
const events = computed(() => matching.value.map(event => withGeometry(event, range.value, now.value)))
const visible = computed(() => mode.value === 'version' ? events.value : events.value.filter(event => event.geometry.visible))
// Running ones by what ends first, then those with no known end, then what has not begun, then what is over.
const rank = event => event.status === '已结束' ? 3 : event.status === '未开始' ? 2 : event.geometry.end == null || event.geometry.permanent ? 1 : 0
const posters = computed(() => [...visible.value].sort((a, b) => rank(a) - rank(b) || (rank(a) === 2 ? a.geometry.start - b.geometry.start : rank(a) === 3 ? b.geometry.end - a.geometry.end : (a.geometry.end ?? 0) - (b.geometry.end ?? 0))))
const endWords = event => { const text = endTime(event); return event.geometry.permanent || event.geometry.end == null ? text : `${text} 截止` }
const counts = computed(() => countEvents(events.value, now.value))
const states = computed(() => feedStates(GAMES.filter(row => !game.value || row.game_id === game.value), publicSnapshots.value, publicErrors.value))
const names = state => states.value.filter(row => row.state === state).map(row => row.name).join('、')
const keptText = state => { const rows = states.value.filter(row => row.state === state); return rows.every(row => row.kept) ? '正在显示已有活动。' : rows.some(row => row.kept) ? '部分游戏显示已有活动，其余没有数据。' : '没有可以显示的旧数据。' }
const empty = computed(() => emptyReason({ filtered: filtered.value && collected.value.length > 0, states: states.value }))
const title = computed(() => mode.value === 'month' ? formatBrowserDateTime(range.value.start).slice(0, 7).replace('-', ' 年 ') + ' 月' : `${localDay(range.value.start)} – ${localDay(range.value.end - 1)}`)
const missing = computed(() => !!openedKey.value && !openedEvent.value && !loading.value && states.value.some(row => row.state !== 'unread'))
const shift = direction => { anchor.value = shiftBrowserCalendarAnchor(anchor.value, mode.value, direction) }

// A subscription always holds one game or all of them, whatever the page is filtered to.
const link = ref(''), linkName = ref(''), linking = ref(false)
async function subscribe(id, name) {
  if (linking.value) return
  linking.value = true; link.value = ''; linkName.value = name
  try {
    const url = new URL((await requestJson('/api/calendar/subscription?game=' + id, { timeoutMs: 10000 })).path, location.origin)
    if (url.origin !== location.origin || url.pathname !== '/api/calendar.ics') throw new Error()
    link.value = url.href
    await navigator.clipboard.writeText(url.href)
    toast.success(`${name}的订阅链接已复制`, { description: '在系统日历中选择“通过网址订阅”。' })
  } catch { if (!link.value) toast.error('没有取得订阅链接，请稍后重试。') } finally { linking.value = false }
}
function save() {
  const total = visible.value.length, count = downloadCalendar(visible.value, marks.all.value)
  if (!count) toast.error('这些活动都没有可用的日期。')
  else toast.success(`已导出 ${count} 个活动`, { description: count < total ? `跳过了 ${total - count} 个日期未知的活动。` : '导入系统日历后生效。' })
}
</script>
<template>
  <div class="wrap flex flex-col gap-5 pt-16 md:pt-9">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div><h1 class="title text-3xl md:text-4xl">活动日历</h1><p class="text-muted-foreground mt-0.5">{{ zoneName() }}<template v-if="events.length">，{{ counts.running }} 个进行中，{{ counts.soon }} 个 3 天内结束<template v-if="counts.maybe">，{{ counts.maybe }} 个预计 3 天内结束</template><template v-if="counts.upcoming">，{{ counts.upcoming }} 个未开始</template></template></p></div>
      <DropdownMenu>
        <DropdownMenuTrigger as-child><Button variant="outline"><BellIcon data-icon="inline-start" />加入系统日历</Button></DropdownMenuTrigger>
        <DropdownMenuContent align="end" class="w-64">
          <DropdownMenuGroup><DropdownMenuItem :disabled="!visible.length" @select="save"><DownloadIcon />导出当前筛选的 {{ visible.length }} 项</DropdownMenuItem></DropdownMenuGroup><DropdownMenuSeparator />
          <DropdownMenuGroup><DropdownMenuLabel>复制订阅链接，不受筛选影响</DropdownMenuLabel><DropdownMenuItem v-for="[id, name] in [['all', '全部游戏'], ...GAMES.map(row => [row.game_id, row.display_name])]" :key="id" :disabled="linking" @select="subscribe(id, name)"><LinkIcon />{{ name }}</DropdownMenuItem></DropdownMenuGroup>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>

    <div class="flex flex-wrap items-center gap-x-3 gap-y-2">
      <ToggleGroup :model-value="game || 'all'" type="single" variant="outline" size="sm" aria-label="按游戏筛选" @update:model-value="value => { if (value) pickGame(value) }"><ToggleGroupItem value="all" class="px-2.5">全部</ToggleGroupItem><ToggleGroupItem v-for="row in GAMES" :key="row.game_id" :value="row.game_id" class="gap-1.5 px-2.5" :class="'line-' + row.game_id"><LineBadge :game="row.game_id" size="sm" />{{ row.display_name }}</ToggleGroupItem></ToggleGroup>
      <Select :model-value="category || 'all'" @update:model-value="value => category = value === 'all' ? '' : value"><SelectTrigger size="sm" aria-label="按类型筛选"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="option in categoryOptions" :key="option.value" :value="option.value || 'all'">{{ option.label }}</SelectItem></SelectGroup></SelectContent></Select>
      <Button size="sm" :variant="followed ? 'secondary' : 'ghost'" :aria-pressed="followed" @click="followed = !followed"><StarIcon data-icon="inline-start" :class="followed && 'fill-current'" />只看关注</Button>
      <Button size="sm" :variant="hideDone ? 'secondary' : 'ghost'" :aria-pressed="hideDone" @click="hideDone = !hideDone">隐藏已完成</Button>
      <Button v-if="filtered" size="sm" variant="link" @click="clearFilters">清除筛选</Button>
      <Tabs v-model="view" class="ml-auto"><TabsList aria-label="显示方式"><TabsTrigger v-for="[value, label] in VIEWS" :key="value" :value="value" class="px-3">{{ label }}</TabsTrigger></TabsList></Tabs>
    </div>

    <Notice v-if="marks.failed.value" tone="warning">浏览器无法保存，标记只在这个页面有效。</Notice>
    <Notice v-if="link" :title="`${linkName}的订阅链接`"><p>包含全部公开活动，不含个人标记。拿到链接的人都能看到。</p><Input readonly :model-value="link" aria-label="订阅链接" class="mt-2" @focus="event => event.target.select()" /><template #action><Button variant="ghost" size="sm" @click="link = ''">收起</Button></template></Notice>
    <Notice v-if="missing" title="链接里的活动已不在当前日历中">它可能已经结束、改期，或被来源撤下。<template #action><Button variant="ghost" size="sm" @click="closeEvent">知道了</Button></template></Notice>
    <Notice v-if="names('read')" tone="warning" :title="`${names('read')}的活动读取失败`">{{ keptText('read') }}</Notice>
    <Notice v-if="names('failed')" tone="warning" :title="`${names('failed')}的活动来源暂时不可用`">{{ keptText('failed') }}</Notice>
    <Notice v-if="names('stale')" :title="`${names('stale')}的活动可能过期`">来源暂时没有更新，时间以官方公告为准。</Notice>
    <Notice v-if="names('partial')" :title="`${names('partial')}的部分来源不可用`">显示其他来源的数据。</Notice>
    <Notice v-if="names('never')" :title="`还没有采集过${names('never')}的活动`">首次采集完成后会显示在这里。</Notice>
    <Notice v-if="events.length && names('unread') && !loading" :title="`${names('unread')}的活动还没有读取`">点“更新显示”再试一次。</Notice>

    <p v-if="loading && !events.length" role="status" class="text-muted-foreground py-14 text-center">正在读取活动</p>
    <Empty v-else-if="!events.length" class="border"><EmptyHeader><EmptyTitle>{{ empty[0] }}</EmptyTitle><EmptyDescription>{{ empty[1] }}</EmptyDescription></EmptyHeader><EmptyContent v-if="filtered"><Button variant="outline" @click="clearFilters">清除筛选</Button></EmptyContent></Empty>
    <div v-else class="flex flex-col gap-4">
      <div class="flex flex-wrap items-center gap-1">
        <template v-if="mode !== 'version'"><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" aria-label="上一段时间" @click="shift(-1)"><ChevronLeftIcon /></Button><Button variant="outline" size="sm" @click="anchor = now">今天</Button><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" aria-label="下一段时间" @click="shift(1)"><ChevronRightIcon /></Button></template>
        <h2 class="px-1 font-medium" aria-live="polite">{{ title }}</h2><span class="text-muted-foreground text-[13px]">{{ visible.length }} 项</span>
        <Tabs v-model="mode" class="ml-auto max-w-full overflow-x-auto"><TabsList aria-label="时间范围"><TabsTrigger v-for="[value, label] in MODES" :key="value" :value="value" class="px-3">{{ label }}</TabsTrigger></TabsList></Tabs>
      </div>
      <div v-if="view === 'poster'">
        <div v-if="posters.length" class="grid gap-3 sm:grid-cols-2 md:gap-4 lg:grid-cols-3 xl:grid-cols-4"><EventPoster v-for="(event, index) in posters" :key="event.id" :event="event" :snapshots="publicSnapshots" :now="now" :start="event.geometry.start" :end="event.geometry.end" :when="endWords(event)" :mark="marks.markOf(event)" :big="!index && posters.length > 4" :class="!index && posters.length > 4 && 'sm:col-span-2 lg:row-span-2'" @open="openEvent" /></div>
        <p v-else class="panel text-muted-foreground py-10 text-center">这段时间没有活动。</p>
      </div>
      <template v-else-if="view === 'list'"><DayList v-if="visible.length" :events="visible" :now="now" /><p v-else class="panel text-muted-foreground py-10 text-center">这段时间没有活动。</p></template>
      <div v-else class="panel overflow-hidden">
        <Timeline :events="visible" :range="range" :now="now" @today="anchor = now" />
        <p class="text-muted-foreground flex flex-wrap gap-x-5 gap-y-1 border-t px-3 py-2.5 text-xs"><span class="flex items-center gap-1.5"><i class="bg-foreground h-2.5 w-5 rounded-[2px]" />卡池</span><span class="flex items-center gap-1.5"><i class="bg-foreground/30 h-2.5 w-5 rounded-[2px]" />其他活动</span><span class="flex items-center gap-1.5"><i class="bg-foreground/30 h-2.5 w-5 [background-image:repeating-linear-gradient(135deg,transparent_0_5px,var(--card)_5px_7px)]" />截止为推算</span><span class="flex items-center gap-1.5"><i class="bg-now h-3 w-0.5" />现在</span></p>
      </div>
    </div>
    <details class="panel px-4 py-3"><summary class="cursor-pointer font-medium">数据来源</summary><div class="mt-3 flex flex-col gap-4"><SourceStatus :rows="states.map(row => [row.name, publicSnapshots[row.game_id]?.events])" :format-time="value => formatBrowserDateTime(value) === '未知' ? '未提供' : formatBrowserDateTime(value)" /><VersionNotes :games="GAMES" :snapshots="publicSnapshots" :game="game" :now="now" /></div></details>
  </div>
</template>
