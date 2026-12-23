<script setup>
import { computed, ref, useTemplateRef, watch } from 'vue'
import { CalendarPlusIcon, ChartGanttIcon, ChevronLeftIcon, ChevronRightIcon, DownloadIcon, EyeOffIcon, GalleryHorizontalEndIcon, LinkIcon, ListIcon, LocateFixedIcon, SlidersHorizontalIcon, StarIcon } from '@lucide/vue'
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
import { MODES, calendarEvents, calendarRange, countEvents, downloadCalendar, emptyReason, endWords, feedStates, localDay, withGeometry, zoneName } from './model.js'

const { route, user, now, marks, allEvents, openEvent, publicSnapshots, publicErrors, calendarLoading: loading, replaceQuery, openedKey, openedEvent, closeEvent } = useWorkspace()

// The view is kept in the browser and shared with the current site. A game in the address goes first.
const saved = readView(user.value, 'calendar') || {}, linked = !!route.value.game && route.value.game !== saved.game
// `list` is the current site's own switch between its two views; the posters are this page's.
const VIEWS = [['poster', '海报', GalleryHorizontalEndIcon], ['chart', '时间轴', ChartGanttIcon], ['list', '列表', ListIcon]]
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
// The lesser controls share one shape and have no frame until they are used.
const quiet = 'data-[size=sm]:h-9 h-9 gap-1.5 border-transparent bg-transparent px-2.5 text-[13.5px] font-medium text-muted-foreground hover:bg-muted hover:text-foreground aria-pressed:border-border aria-pressed:bg-muted aria-pressed:text-foreground max-md:justify-start'
// On a phone the lesser controls wait behind one button, which counts what they changed.
const unfolded = ref(false), changed = computed(() => [category.value, followed.value, hideDone.value, mode.value !== 'version'].filter(Boolean).length)

const collected = computed(() => calendarEvents({ mode: mode.value, games: GAMES, snapshots: publicSnapshots.value, all: allEvents.value, game: game.value, now: now.value }))
const matching = computed(() => collected.value.filter(event => (!category.value || event.type === category.value) && (!followed.value || marks.markOf(event).follow) && (!hideDone.value || !marks.markOf(event).done)))
const range = computed(() => calendarRange(mode.value, anchor.value, matching.value, now.value))
const events = computed(() => matching.value.map(event => withGeometry(event, range.value, now.value)))
const visible = computed(() => mode.value === 'version' ? events.value : events.value.filter(event => event.geometry.visible))
// Running ones by what ends first, then those with no known end, then what has not begun, then what is over.
const rank = event => event.status === '已结束' ? 3 : event.status === '未开始' ? 2 : event.geometry.end == null || event.geometry.permanent ? 1 : 0
const posters = computed(() => [...visible.value].sort((a, b) => rank(a) - rank(b) || (rank(a) === 2 ? a.geometry.start - b.geometry.start : rank(a) === 3 ? b.geometry.end - a.geometry.end : (a.geometry.end ?? 0) - (b.geometry.end ?? 0))))
const counts = computed(() => countEvents(events.value, now.value))
const states = computed(() => feedStates(GAMES.filter(row => !game.value || row.game_id === game.value), publicSnapshots.value, publicErrors.value))
const names = state => states.value.filter(row => row.state === state).map(row => row.name).join('、')
const keptText = state => { const rows = states.value.filter(row => row.state === state); return rows.every(row => row.kept) ? '正在显示已有活动。' : rows.some(row => row.kept) ? '部分游戏显示已有活动，其余没有数据。' : '没有可以显示的旧数据。' }
const empty = computed(() => emptyReason({ filtered: filtered.value && collected.value.length > 0, states: states.value }))
const title = computed(() => mode.value === 'month' ? formatBrowserDateTime(range.value.start).slice(0, 7).replace('-', ' 年 ') + ' 月' : `${localDay(range.value.start)} – ${localDay(range.value.end - 1)}`)
const missing = computed(() => !!openedKey.value && !openedEvent.value && !loading.value && states.value.some(row => row.state !== 'unread'))
const shift = direction => { anchor.value = shiftBrowserCalendarAnchor(anchor.value, mode.value, direction) }
const timeline = useTemplateRef('timeline')
function showToday() { anchor.value = now.value; timeline.value?.showToday() }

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
  <div class="wrap flex flex-col gap-4 pt-16 md:pt-10">
    <header class="flex flex-wrap items-end justify-between gap-x-7 gap-y-4">
      <div><h1 class="title text-[2rem] leading-tight md:text-[2.5rem]">活动日历</h1><p class="text-muted-foreground mt-1">{{ events.length ? [`${counts.running} 个进行中`, counts.soon && `${counts.soon} 个 3 天内结束`, counts.maybe && `${counts.maybe} 个预计 3 天内结束`, counts.upcoming && `${counts.upcoming} 个未开始`].filter(Boolean).join('，') : '三款游戏的限时活动和卡池' }}</p></div>
      <div class="flex max-w-full flex-wrap items-center gap-x-3 gap-y-2.5">
        <ToggleGroup :model-value="game || 'all'" type="single" aria-label="按游戏筛选" @update:model-value="value => { if (value) pickGame(value) }"><ToggleGroupItem value="all">全部</ToggleGroupItem><ToggleGroupItem v-for="row in GAMES" :key="row.game_id" :value="row.game_id"><LineBadge :game="row.game_id" size="sm" class="max-[22rem]:hidden" />{{ row.display_name }}</ToggleGroupItem></ToggleGroup>
        <ToggleGroup :model-value="view" type="single" aria-label="看法" @update:model-value="value => { if (value) view = value }"><ToggleGroupItem v-for="[value, label, icon] in VIEWS" :key="value" :value="value"><component :is="icon" class="max-[24rem]:hidden" aria-hidden="true" />{{ label }}</ToggleGroupItem></ToggleGroup>
        <Button variant="outline" class="px-3 md:hidden" :aria-expanded="unfolded" aria-controls="calendar-filters" @click="unfolded = !unfolded"><SlidersHorizontalIcon data-icon="inline-start" class="max-[24rem]:hidden" />筛选<span v-if="changed" class="num">{{ changed }}</span></Button>
      </div>
    </header>

    <div id="calendar-filters" class="items-center gap-1 max-md:rounded-lg max-md:border max-md:bg-card max-md:p-2 md:-mx-2.5 md:flex md:flex-wrap" :class="unfolded ? 'grid grid-cols-2' : 'hidden'">
      <Select v-model="mode"><SelectTrigger size="sm" aria-label="时间范围" :class="[quiet, 'max-md:w-full max-md:justify-between']"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="[value, label] in MODES" :key="value" :value="value">{{ label }}</SelectItem></SelectGroup></SelectContent></Select>
      <span class="text-muted-foreground flex flex-wrap items-center text-[13.5px] max-md:order-last max-md:col-span-2 md:mr-auto">
        <Button v-if="mode !== 'version'" variant="ghost" size="icon-sm" :class="[quiet, 'justify-center pointer-coarse:size-11']" aria-label="上一段时间" @click="shift(-1)"><ChevronLeftIcon /></Button>
        <span class="px-2.5 whitespace-nowrap md:px-1" aria-live="polite">{{ title }}，{{ visible.length }} 项<template v-if="zoneName() !== '北京时间'">，{{ zoneName() }}</template></span>
        <Button v-if="mode !== 'version'" variant="ghost" size="icon-sm" :class="[quiet, 'justify-center pointer-coarse:size-11']" aria-label="下一段时间" @click="shift(1)"><ChevronRightIcon /></Button>
        <Button v-if="mode !== 'version' || view === 'chart'" size="sm" variant="ghost" :class="[quiet, 'max-md:ml-auto']" @click="showToday"><LocateFixedIcon data-icon="inline-start" />回到今天</Button>
      </span>
      <Select :model-value="category || 'all'" @update:model-value="value => category = value === 'all' ? '' : value"><SelectTrigger size="sm" aria-label="按类型筛选" :class="[quiet, 'max-md:w-full max-md:justify-between']"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="option in categoryOptions" :key="option.value" :value="option.value || 'all'">{{ option.label }}</SelectItem></SelectGroup></SelectContent></Select>
      <Button size="sm" variant="ghost" :class="quiet" :aria-pressed="followed" @click="followed = !followed"><StarIcon data-icon="inline-start" :class="followed && 'fill-current'" />只看关注</Button>
      <Button size="sm" variant="ghost" :class="quiet" :aria-pressed="hideDone" @click="hideDone = !hideDone"><EyeOffIcon data-icon="inline-start" />隐藏已完成</Button>
      <Button v-if="filtered" size="sm" variant="ghost" :class="[quiet, 'text-foreground underline underline-offset-4']" @click="clearFilters">清除筛选</Button>
      <DropdownMenu>
        <DropdownMenuTrigger as-child><Button size="sm" variant="ghost" :class="quiet" title="加入系统日历"><CalendarPlusIcon data-icon="inline-start" /><span class="md:max-xl:sr-only">加入系统日历</span></Button></DropdownMenuTrigger>
        <DropdownMenuContent align="end" class="w-64">
          <DropdownMenuGroup><DropdownMenuItem :disabled="!visible.length" @select="save"><DownloadIcon />导出当前筛选的 {{ visible.length }} 项</DropdownMenuItem></DropdownMenuGroup><DropdownMenuSeparator />
          <DropdownMenuGroup><DropdownMenuLabel>复制订阅链接，不受筛选影响</DropdownMenuLabel><DropdownMenuItem v-for="[id, name] in [['all', '全部游戏'], ...GAMES.map(row => [row.game_id, row.display_name])]" :key="id" :disabled="linking" @select="subscribe(id, name)"><LinkIcon />{{ name }}</DropdownMenuItem></DropdownMenuGroup>
        </DropdownMenuContent>
      </DropdownMenu>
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
    <Timeline v-else-if="view === 'chart'" ref="timeline" :events="visible" :range="range" :now="now" @today="showToday" />
    <p v-else-if="!visible.length" class="panel text-muted-foreground py-14 text-center">这段时间没有活动。</p>
    <DayList v-else-if="view === 'list'" :events="visible" :now="now" />
    <div v-else class="grid gap-3.5 sm:grid-cols-2 md:gap-[1.125rem] lg:grid-cols-3 xl:grid-cols-4 3xl:grid-cols-5 min-[135rem]:grid-cols-6"><EventPoster v-for="(event, index) in posters" :key="event.id" :event="event" :snapshots="publicSnapshots" :now="now" :start="event.geometry.start" :end="event.geometry.end" :when="endWords(event)" :mark="marks.markOf(event)" :big="!index && posters.length > 4" :class="!index && posters.length > 4 && 'sm:col-span-2 lg:row-span-2'" @open="openEvent" /></div>
    <details class="panel px-4 py-3"><summary class="cursor-pointer font-medium">数据来源</summary><div class="mt-3 flex flex-col gap-4"><SourceStatus :rows="states.map(row => [row.name, publicSnapshots[row.game_id]?.events])" :format-time="value => formatBrowserDateTime(value) === '未知' ? '未提供' : formatBrowserDateTime(value)" /><VersionNotes :games="GAMES" :snapshots="publicSnapshots" :game="game" :now="now" /></div></details>
  </div>
</template>
