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
import SourceStatus from '@/components/SourceStatus.vue'
import { readAt } from '@/app/format.js'
import { GAMES } from '@/app/games.js'
import { calendarAddress, gameAddress } from '@/app/router.js'
import { useWorkspace } from '@/app/workspace.js'
import { findTab, tabsFor } from './tabs.js'
import { provideGame } from './use-game.js'

const workspace = useWorkspace(), { state, route, user, now, games, characters, choose, syncing, sync, dataKey, replaceQuery } = workspace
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
const strip = ref(null)
watch([() => current.value?.id, strip], async () => {
  await nextTick()
  const link = strip.value?.querySelector('[aria-current=page]')
  if (link) strip.value.scrollLeft += link.getBoundingClientRect().left - strip.value.getBoundingClientRect().left - (strip.value.clientWidth - link.offsetWidth) / 2
})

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
  <div class="flex flex-col gap-6" :class="'line-' + id">
    <nav aria-label="切换游戏" class="grid grid-cols-3 gap-2 md:hidden"><a v-for="row in GAMES" :key="row.game_id" :href="gameAddress(row.game_id)" :aria-current="row.game_id === id ? 'page' : undefined" class="bg-card aria-[current=page]:border-foreground focus-visible:ring-ring/50 flex h-11 items-center justify-center gap-2 rounded-md border outline-none focus-visible:ring-3 aria-[current=page]:font-semibold"><LineBadge :game="row.game_id" />{{ row.display_name }}</a></nav>
    <header class="flex flex-wrap items-center gap-x-4 gap-y-3">
      <LineBadge :game="id" size="lg" />
      <div class="min-w-0"><h1 class="text-2xl leading-tight font-semibold">{{ game.name }}</h1><p class="text-muted-foreground text-[13px]"><span v-if="expired" class="text-destructive font-medium">授权已过期，</span>{{ [character && [summary.nickname || character.name, summary.level != null && `${summary.level} 级`].filter(Boolean).join(' · '), character?.source, fetchedAt ? `读取于 ${readAt(fetchedAt, now)}` : character && '尚未同步'].filter(Boolean).join('，') }}</p></div>
      <div class="flex flex-wrap items-center gap-2 sm:ml-auto">
        <Select v-if="options.length > 1" :model-value="character?.key" @update:model-value="key => choose(id, key)"><SelectTrigger aria-label="切换角色" class="min-w-44"><span class="truncate">{{ character ? optionText(character) : '选择角色' }}</span></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="row in options" :key="row.key" :value="row.key">{{ optionText(row) }}<span class="text-muted-foreground">{{ row.source }}</span></SelectItem></SelectGroup></SelectContent></Select>
        <Button as="a" variant="outline" :href="calendarAddress(id)"><CalendarRangeIcon data-icon="inline-start" />活动</Button>
        <Button v-if="expired" as="a" :href="`#/accounts?login=${id}`">重新授权</Button>
        <Button v-else-if="settled" :disabled="syncing" :aria-busy="syncing || undefined" @click="sync()"><Spinner v-if="syncing" data-icon="inline-start" /><RefreshCwIcon v-else data-icon="inline-start" />{{ syncing ? '正在同步' : '同步' }}</Button>
      </div>
    </header>
    <Notice v-if="syncNotes.length" title="部分内容没有同步成功"><ul><li v-for="note in syncNotes" :key="note">{{ note }}</li></ul></Notice>

    <Empty v-if="!owned && !state.loading" class="border"><EmptyHeader><EmptyTitle>还没有{{ game.name }}的授权</EmptyTitle><EmptyDescription>添加授权后，这里显示体力、角色、抽卡和进度。活动日历不需要授权。</EmptyDescription></EmptyHeader><EmptyContent><Button as="a" :href="`#/accounts?login=${id}`">添加授权</Button></EmptyContent></Empty>
    <Empty v-else-if="owned && !state.selected" class="border"><EmptyHeader><EmptyTitle>当前角色的授权已失效</EmptyTitle><EmptyDescription>请重新选择角色，或到账号页检查授权。</EmptyDescription></EmptyHeader><EmptyContent><div class="flex flex-wrap justify-center gap-2"><Button v-for="row in options" :key="row.key" variant="outline" @click="choose(id, row.key)">{{ optionText(row) }}</Button><Button as="a" href="#/accounts">检查授权</Button></div></EmptyContent></Empty>
    <Empty v-else-if="state.selected?.state === 'revoked'" class="border"><EmptyHeader><EmptyTitle>这项授权已撤销</EmptyTitle><EmptyDescription>重新授权后继续同步。</EmptyDescription></EmptyHeader><EmptyContent><Button as="a" :href="`#/accounts?login=${id}`">重新授权</Button></EmptyContent></Empty>
    <Empty v-else-if="state.selected && !state.role" class="border"><EmptyHeader><EmptyTitle>这项授权里没有角色</EmptyTitle><EmptyDescription>请到账号页检查，或重新授权。</EmptyDescription></EmptyHeader><EmptyContent><Button as="a" href="#/accounts">检查授权</Button></EmptyContent></Empty>
    <Empty v-else-if="state.selected && !capabilities.length" class="border"><EmptyHeader><EmptyTitle>这项授权不提供数据</EmptyTitle><EmptyDescription>请到账号页检查授权状态。</EmptyDescription></EmptyHeader><EmptyContent><Button as="a" href="#/accounts">检查授权</Button></EmptyContent></Empty>
    <template v-else-if="settled">
      <nav ref="strip" :aria-label="`${game.name}的栏目`" class="-mx-4 overflow-x-auto border-b px-4 [scrollbar-width:none] md:mx-0 md:px-0"><ul class="flex gap-5"><li v-for="tab in tabs" :key="tab.id"><a :href="gameAddress(id, tab.id)" :aria-current="tab.id === current.id ? 'page' : undefined" class="text-muted-foreground hover:text-foreground aria-[current=page]:text-foreground focus-visible:ring-ring/50 flex h-10 items-center border-b-[3px] border-transparent whitespace-nowrap outline-none focus-visible:ring-3 focus-visible:ring-inset aria-[current=page]:border-(--line) aria-[current=page]:font-medium pointer-coarse:h-11">{{ tab.label }}</a></li></ul></nav>
      <component :is="current.component" :key="`${dataKey}:${current.id}`" />
      <details class="border-t pt-3"><summary class="cursor-pointer font-medium">数据状态</summary><SourceStatus class="mt-3" :rows="statusRows" /></details>
    </template>
    <p v-else role="status" class="text-muted-foreground flex items-center gap-2 py-10"><Spinner />正在读取</p>
  </div>
</template>
