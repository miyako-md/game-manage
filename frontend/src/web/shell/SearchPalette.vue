<script setup>
import { computed, ref, watch } from 'vue'
import { ListboxContent, ListboxFilter, ListboxGroup, ListboxGroupLabel, ListboxItem, ListboxRoot } from 'reka-ui'
import { CalendarRangeIcon, ListOrderedIcon, MonitorSmartphoneIcon, SearchIcon, UserRoundIcon } from '@lucide/vue'
import { buildSearchIndex, groupResults, searchItems } from '../../search-index.js'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import LineBadge from '@/components/LineBadge.vue'
import { useWorkspace } from '@/app/workspace.js'
import { ARCHIVES, gameOf, PUBLIC_CAPABILITIES } from '@/app/games.js'
import { tabLabel } from '@/game/tabs.js'

// It only finds places in the app and opens them; it never asks a server for anything.
const open = defineModel('open', { type: Boolean })
const { overview, now, go } = useWorkspace()
const PAGES = [
  { label: '今日', href: '#/', hint: '时刻表、体力和近期截止' }, { label: '活动日历', href: '#/calendar', hint: '三款游戏的活动和卡池' },
  { label: '账号', href: '#/accounts', hint: '游戏授权、QQ 绑定和站点管理' }, { label: '登录会话', href: '#/sessions', hint: '登录过本站的设备' },
]
const ICONS = { '#/': ListOrderedIcon, '#/calendar': CalendarRangeIcon, '#/accounts': UserRoundIcon, '#/sessions': MonitorSmartphoneIcon }
const query = ref('')
watch(open, () => { query.value = '' })
// Both names of a tab find it: the one shown here and the shared one.
const renamed = item => { const [kind, game, tab] = item.key.split(':'), label = kind === 'section' && tabLabel(game, tab, item.title); return label && label !== item.title ? [{ ...item, title: label }, { ...item, key: item.key + ':former' }] : [item] }
const index = computed(() => open.value ? buildSearchIndex({ pages: PAGES, snapshots: overview.snapshots.value, now: now.value,
  games: overview.games.value.map(game => ({ ...game, capabilities: [...game.capabilities, ...PUBLIC_CAPABILITIES] })).concat(ARCHIVES) }).flatMap(renamed) : [])
const groups = computed(() => { const seen = new Set(); return groupResults(searchItems(index.value, query.value).filter(item => !seen.has(item.href + item.kind + (item.kind === 'section' ? '' : item.key)) && seen.add(item.href + item.kind + (item.kind === 'section' ? '' : item.key)))) })
function choose(item) { open.value = false; go(item.href) }
</script>
<template>
  <Dialog v-model:open="open">
    <DialogContent class="top-[12vh] translate-y-0 gap-0 overflow-hidden p-0 sm:max-w-xl" :show-close-button="false">
      <DialogTitle class="sr-only">搜索</DialogTitle><DialogDescription class="sr-only">搜索页面、游戏、栏目、角色和活动，回车打开</DialogDescription>
      <ListboxRoot :model-value="undefined" highlight-on-hover class="flex max-h-[70dvh] flex-col" @update:model-value="choose">
        <div class="flex items-center gap-2.5 border-b px-4"><SearchIcon class="text-muted-foreground size-4 shrink-0" aria-hidden="true" /><ListboxFilter v-model="query" auto-focus aria-label="搜索" placeholder="页面、游戏、栏目、角色或活动" class="placeholder:text-muted-foreground h-12 min-w-0 flex-1 bg-transparent text-base outline-none" /><kbd class="text-muted-foreground text-xs max-md:hidden" aria-hidden="true">Esc</kbd></div>
        <ListboxContent class="overflow-y-auto p-2" aria-label="搜索结果">
          <ListboxGroup v-for="group in groups" :key="group.kind">
            <ListboxGroupLabel class="text-muted-foreground px-2 pt-2 pb-1 text-xs font-medium">{{ group.label }}</ListboxGroupLabel>
            <ListboxItem v-for="item in group.items" :key="item.key" :value="item" class="data-highlighted:bg-muted flex min-h-11 cursor-pointer items-center gap-3 rounded-md px-2 py-1.5 outline-none">
              <LineBadge v-if="gameOf(item.gameId)" :game="item.gameId" /><component :is="ICONS[item.href]" v-else class="text-muted-foreground mx-1 size-4 shrink-0" aria-hidden="true" />
              <span class="min-w-0 flex-1"><span class="block truncate font-medium">{{ item.title }}</span><span v-if="item.hint" class="text-muted-foreground block truncate text-[13px]">{{ item.hint }}</span></span>
            </ListboxItem>
          </ListboxGroup>
          <p v-if="!groups.length" role="status" class="text-muted-foreground px-2 py-8 text-center">没有匹配的结果，换个名字或游戏名试试。</p>
        </ListboxContent>
      </ListboxRoot>
    </DialogContent>
  </Dialog>
</template>
