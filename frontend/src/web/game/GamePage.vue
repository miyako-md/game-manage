<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { CalendarRangeIcon, RefreshCwIcon } from '@lucide/vue'
import { capabilityLabel } from '../../cloud-display.js'
import { summaryFor } from '../../dashboard.js'
import { readView, saveView } from '../../workspace-view.js'
import { Button } from '@/components/ui/button'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyTitle } from '@/components/ui/empty'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import LineBadge from '@/components/LineBadge.vue'
import Notice from '@/components/Notice.vue'
import Picture from '@/components/Picture.vue'
import Ring from '@/components/Ring.vue'
import SourceStatus from '@/components/SourceStatus.vue'
import { heroArt, newestFull } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import { gameOf } from '@/app/games.js'
import { dailyTasks } from '../../overview-data.js'
import { staminaOf } from '@/app/stamina.js'
import { calendarAddress, gameAddress } from '@/app/router.js'
import { useWorkspace } from '@/app/workspace.js'
import { findTab, tabsFor } from './tabs.js'
import { provideGame } from './use-game.js'

const workspace = useWorkspace(), { state, route, user, now, games, characters, choose, syncing, sync, dataKey, replaceQuery, cards } = workspace
const id = route.value.game
const game = provideGame(id), { snapshots, capabilities, character } = game
const owned = computed(() => games.value.some(row => row.game_id === id))
const options = computed(() => characters.value[id])
const summary = computed(() => summaryFor({ game_id: id, capabilities: capabilities.value }, snapshots.value))
const expired = computed(() => ['expired', 'auth_expired'].includes(state.selected?.state) || capabilities.value.some(cap => [snapshots.value[cap]?.state, snapshots.value[cap]?.poll_status?.state].includes('auth_expired')))
const fetchedAt = computed(() => capabilities.value.map(cap => snapshots.value[cap]?.fetched_at).filter(Boolean).sort().at(-1))

// The address first, then the tab read last, then the first one. An address without a tab is completed,
// so that reloading, sharing and going back all lead to the same place.
const tabs = computed(() => tabsFor(id, game.allCapabilities.value))
const asked = computed(() => route.value.page === 'game' && route.value.game === id ? route.value.query.get('tab') : null)
const current = computed(() => tabs.value.find(tab => tab.id === (findTab(id, tabs.value, asked.value) || findTab(id, tabs.value, readView(user.value, id)))) || tabs.value[0])
const settled = computed(() => !!state.selected && capabilities.value.length > 0)
watch([asked, () => current.value?.id, settled], ([raw, tab, ready]) => {
  if (!ready || !tab || route.value.page !== 'game' || route.value.game !== id) return
  saveView(user.value, id, tab)
  // `guides` stays in the address: the character page opens its guides with it.
  if (raw !== tab && !(id === 'nte' && raw === 'guides')) replaceQuery({ tab })
}, { immediate: true })

// A long row of tabs opens on the current one. Only the row scrolls, never the page.
const strip = ref(null), head = ref(null)
watch([() => current.value?.id, strip], async ([tab], [before]) => {
  await nextTick()
  // A reader below the page's head stays there: the new tab starts right under the row of tabs.
  if (tab && before && tab !== before && head.value && scrollY > head.value.offsetHeight) scrollTo({ top: head.value.offsetHeight, behavior: 'instant' })
  const link = strip.value?.querySelector('[aria-current=page]')
  if (link) strip.value.scrollLeft += link.getBoundingClientRect().left - strip.value.getBoundingClientRect().left - (strip.value.clientWidth - link.offsetWidth) / 2
})

// The page's head: stamina of the character that is open, and what is left today. Old readings are named as such.
const outdated = computed(() => expired.value || !!snapshots.value.stamina?.stale || snapshots.value.stamina?.state === 'error')
// Endfield's stamina comes with the other grant, which the overview has already joined for the same character.
const card = computed(() => cards.value.find(row => row.game_id === id && row.entry?.key === character.value?.key))
const own = computed(() => staminaOf(summary.value, { outdated: outdated.value, now: now.value })), stamina = computed(() => own.value.state === 'none' && card.value ? card.value.stamina : own.value)
const tasksOf = (row, snaps) => dailyTasks([row], { [id]: snaps }, now.value)
const tasks = computed(() => {
  if (!character.value) return []
  const mine = tasksOf({ game_id: id, display_name: game.name, capabilities: capabilities.value }, snapshots.value)
  return (mine.length || !card.value ? mine : tasksOf(card.value, card.value.snapshots)).slice(0, 4)
})
const POSITIONS = { wuthering_waves: 'object-[50%_36%]', nte: 'object-[50%_20%]', endfield: 'object-[50%_46%]' }

const PROVIDERS = { hypergryph: '鹰角', skland: '森空岛' }
const running = message => /排队|刷新中|正在读取/.test(message)
const syncNotes = computed(() => Object.entries(state.refreshing).filter(([, message]) => message && !running(message)).map(([key, message]) => {
  const [provider, cap] = key.includes(':') ? key.split(':') : ['', key]
  return `${provider ? PROVIDERS[provider] : ''}${capabilityLabel(cap)}：${message}`
}))
const optionText = row => [row.name, row.server, row.uid && `UID ${row.uid}`, row.isDefault && '默认'].filter(Boolean).join('，')
const statusRows = computed(() => {
  const providers = Object.entries(game.sourceSnapshots.value)
  const own = id === 'endfield' && providers.length ? providers.flatMap(([provider, parts]) => Object.entries(parts).map(([cap, snapshot]) => [cap === 'account' ? `${PROVIDERS[provider]}角色资料` : cap, snapshot])) : capabilities.value.map(cap => [cap, snapshots.value[cap]])
  return [...own, ['news', snapshots.value.news], ['events', snapshots.value.events]]
})
</script>
<template>
  <div :class="'line-' + id">
    <header ref="head" class="page-head on-art relative isolate overflow-hidden bg-[#0b0e12]">
      <Picture :candidates="[heroArt(id)]" class="absolute inset-0 size-full object-cover max-md:h-[72%]" :class="POSITIONS[id]" eager />
      <Picture v-if="id === 'wuthering_waves'" :candidates="[newestFull]" class="absolute top-2 right-[min(7%,calc(47%-34rem))] h-[53rem] max-w-none max-md:top-3 max-md:-right-[4%] max-md:h-auto max-md:w-[108%]" eager />
      <div class="absolute inset-0 bg-[linear-gradient(0deg,rgb(var(--shade)/0.94),rgb(var(--shade)/0.3)_34%,transparent_60%),linear-gradient(90deg,rgb(var(--shade)/0.92),rgb(var(--shade)/0.62)_36%,transparent_68%)] max-md:bg-[linear-gradient(0deg,rgb(var(--shade))_30%,rgb(var(--shade)/0.74)_58%,transparent_88%)]" />
      <div class="wrap relative flex min-h-[20rem] flex-col justify-center gap-5 py-7 max-md:gap-4 max-md:pt-40 max-md:pb-5">
        <div class="flex flex-wrap items-end justify-between gap-x-6 gap-y-3 md:contents">
          <h1 class="min-w-0"><span class="flex items-center gap-2 text-[15px] font-semibold text-(--line-text)"><LineBadge :game="id" />{{ game.name }}</span><span class="title mt-1 block text-4xl leading-tight [overflow-wrap:anywhere] [text-shadow:0_2px_14px_rgb(0_0_0/0.5)] md:text-[3.25rem]">{{ character ? summary.nickname || character.name : owned ? '选择角色' : '还没有授权' }}</span></h1>
          <div class="flex flex-wrap items-center gap-2 md:order-last xl:absolute xl:right-[clamp(1rem,3.2vw,3.25rem)] xl:bottom-6">
            <Select v-if="options.length > 1" :model-value="character?.key" @update:model-value="key => choose(id, key)"><SelectTrigger aria-label="切换角色" class="min-w-44 border-white/25 bg-black/45 backdrop-blur"><span class="truncate">{{ character ? optionText(character) : '选择角色' }}</span></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="row in options" :key="row.key" :value="row.key">{{ optionText(row) }}<span class="text-muted-foreground">{{ row.source }}</span></SelectItem></SelectGroup></SelectContent></Select>
            <Button as="a" variant="outline" :href="calendarAddress(id)" class="border-white/25 bg-black/45 text-white backdrop-blur hover:bg-black/65 hover:text-white max-md:size-11 max-md:px-0! dark:bg-black/45"><CalendarRangeIcon data-icon="inline-start" /><span class="max-md:sr-only">活动</span></Button>
            <Button v-if="expired" as="a" :href="`#/accounts?login=${id}`" class="bg-(--line) text-(--line-on) hover:bg-(--line)/85">重新授权</Button>
            <Button v-else-if="settled" :disabled="syncing" :aria-busy="syncing || undefined" class="bg-(--line) text-(--line-on) hover:bg-(--line)/85 max-md:size-11 max-md:px-0!" @click="sync()"><Spinner v-if="syncing" data-icon="inline-start" /><RefreshCwIcon v-else data-icon="inline-start" /><span class="max-md:sr-only">{{ syncing ? '正在同步' : '同步' }}</span></Button>
          </div>
        </div>
        <p class="-mt-3 text-[15px] text-white/85 max-md:-mt-2"><span v-if="expired" class="text-destructive font-medium">授权已过期，</span>{{ [character && summary.level != null && `${summary.level} 级`, character?.server, character?.source, fetchedAt ? `读取于 ${readAt(fetchedAt, now)}` : character && '尚未同步'].filter(Boolean).join('，') }}</p>
        <div v-if="character && settled" class="flex flex-wrap items-center gap-x-6 gap-y-4">
          <Ring v-if="stamina.state !== 'none'" :value="stamina.state === 'unknown' ? null : stamina.value" :max="stamina.maximum" :muted="stamina.state === 'old'" :size="96" :stroke="7" :label="gameOf(id).resource"><b class="num text-[2.125rem] leading-none" aria-hidden="true">{{ stamina.value ?? '—' }}</b></Ring>
          <p v-if="stamina.state !== 'none'" class="leading-relaxed"><b class="block text-lg leading-snug font-semibold">{{ gameOf(id).resource }}</b><span class="text-white/80">上限 {{ stamina.maximum ?? '未提供' }}</span><br /><span :class="stamina.state === 'full' ? 'text-now font-medium' : 'text-white/80'">{{ stamina.state === 'full' ? '已满，不再恢复' : stamina.text }}</span></p>
          <dl v-if="tasks.length" class="flex flex-wrap gap-x-8 gap-y-3 md:border-l md:border-white/20 md:pl-6"><div v-for="task in tasks" :key="task.key" :class="task.pending && 'opacity-60'"><dt class="text-[13px] text-white/75">{{ task.name }}{{ task.pending ? '，待更新' : '' }}</dt><dd class="text-white/75"><template v-if="task.total != null"><b class="num mr-1 text-4xl text-white">{{ task.current }}</b>/ {{ task.total }}</template><b v-else class="text-xl leading-9 font-semibold text-white">还剩 {{ task.current }} {{ task.unit }}</b></dd></div></dl>
        </div>
      </div>
    </header>
    <nav v-if="settled && owned && capabilities.length && state.role && state.selected?.state !== 'revoked'" :aria-label="`${game.name}的栏目`" class="bg-background/95 sticky top-0 z-20 border-b backdrop-blur"><ul ref="strip" class="wrap slide flex gap-1 overflow-x-auto [scrollbar-width:none]"><li v-for="tab in tabs" :key="tab.id" class="first:-ml-4"><a :href="gameAddress(id, tab.id)" :aria-current="tab.id === current.id ? 'page' : undefined" class="text-muted-foreground hover:text-foreground aria-[current=page]:text-foreground focus-visible:ring-ring/50 relative flex h-14 items-center px-4 text-[15px] whitespace-nowrap outline-none tab-mark aria-[current=page]:font-semibold focus-visible:ring-3 focus-visible:ring-inset">{{ tab.label }}</a></li></ul></nav>
    <div class="wrap flex flex-col gap-6 pt-7">
    <Notice v-if="syncNotes.length" title="部分内容没有同步成功"><ul><li v-for="note in syncNotes" :key="note">{{ note }}</li></ul></Notice>

    <Empty v-if="!owned && !state.loading" class="border"><EmptyHeader><EmptyTitle>还没有{{ game.name }}的授权</EmptyTitle><EmptyDescription>添加授权后，这里显示体力、角色、抽卡和进度。活动日历不需要授权。</EmptyDescription></EmptyHeader><EmptyContent><Button as="a" :href="`#/accounts?login=${id}`">添加授权</Button></EmptyContent></Empty>
    <Empty v-else-if="owned && !state.selected" class="border"><EmptyHeader><EmptyTitle>当前角色的授权已失效</EmptyTitle><EmptyDescription>请重新选择角色，或到账号页检查授权。</EmptyDescription></EmptyHeader><EmptyContent><div class="flex flex-wrap justify-center gap-2"><Button v-for="row in options" :key="row.key" variant="outline" @click="choose(id, row.key)">{{ optionText(row) }}</Button><Button as="a" href="#/accounts">检查授权</Button></div></EmptyContent></Empty>
    <Empty v-else-if="state.selected?.state === 'revoked'" class="border"><EmptyHeader><EmptyTitle>这项授权已撤销</EmptyTitle><EmptyDescription>重新授权后继续同步。</EmptyDescription></EmptyHeader><EmptyContent><Button as="a" :href="`#/accounts?login=${id}`">重新授权</Button></EmptyContent></Empty>
    <Empty v-else-if="state.selected && !state.role" class="border"><EmptyHeader><EmptyTitle>这项授权里没有角色</EmptyTitle><EmptyDescription>请到账号页检查，或重新授权。</EmptyDescription></EmptyHeader><EmptyContent><Button as="a" href="#/accounts">检查授权</Button></EmptyContent></Empty>
    <Empty v-else-if="state.selected && !capabilities.length" class="border"><EmptyHeader><EmptyTitle>这项授权不提供数据</EmptyTitle><EmptyDescription>请到账号页检查授权状态。</EmptyDescription></EmptyHeader><EmptyContent><Button as="a" href="#/accounts">检查授权</Button></EmptyContent></Empty>
    <template v-else-if="settled">
      <component :is="current.component" :key="`${dataKey}:${current.id}`" />
      <details class="panel px-4 py-3"><summary class="cursor-pointer font-medium">数据状态</summary><SourceStatus class="mt-3" :rows="statusRows" /></details>
    </template>
    <p v-else role="status" class="text-muted-foreground flex items-center gap-2 py-10"><Spinner />正在读取</p>
    </div>
  </div>
</template>
