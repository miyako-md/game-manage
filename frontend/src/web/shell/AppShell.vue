<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { BookOpenIcon, CalendarDaysIcon, CircleUserRoundIcon, Clock3Icon, DownloadIcon, EllipsisIcon, LogOutIcon, MonitorIcon, MonitorSmartphoneIcon, MoonIcon, RefreshCwIcon, SearchIcon, SunIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { nextThemeMode, setThemeMode, themeMode } from '../../theme.js'
import { subscribeSessionInvalidation } from '../../http-client.js'
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel, DropdownMenuRadioGroup, DropdownMenuRadioItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { TooltipProvider } from '@/components/ui/tooltip'
import { lazyPage } from '@/app/lazy-page.js'
import { gameAddress } from '@/app/router.js'
import { ARCHIVES, archiveOf, GAMES } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import LineBadge from '@/components/LineBadge.vue'
import Notice from '@/components/Notice.vue'
import Ring from '@/components/Ring.vue'
import Logo from './Logo.vue'
import SearchPalette from './SearchPalette.vue'

const SystemUpdateDialog = lazyPage(() => import('./SystemUpdateDialog.vue'))
const { state, route, cards, isAdmin, refreshing, refreshPage, signOut, signingOut, go } = useWorkspace()
const PAGES = [{ page: 'today', href: '#/', label: '今日', icon: Clock3Icon }, { page: 'calendar', href: '#/calendar', label: '活动日历', short: '活动', icon: CalendarDaysIcon }]
const MODES = { light: ['浅色', SunIcon], dark: ['深色', MoonIcon], auto: ['跟随系统', MonitorIcon] }
const searching = ref(false), updating = ref(false), main = ref(null)
const current = page => route.value.page === page ? 'page' : undefined
const macKeys = /Mac|iPhone|iPad/.test(navigator.platform || '')
// The ring is only as good as the last reading: an old one is drawn faint, an unknown one is empty.
const games = computed(() => GAMES.map(game => {
  const card = cards.value.find(row => row.game_id === game.game_id), stamina = card?.stamina, known = !!stamina && !['none', 'unknown'].includes(stamina.state)
  const words = !card ? '还没有授权' : card.expired ? '授权过期' : known ? `${game.resource} ${stamina.value} / ${stamina.maximum}，${stamina.text}` : stamina.text
  return { ...game, card, known, value: known ? stamina.value : null, max: known ? stamina.maximum : null, old: stamina?.state === 'old', full: stamina?.state === 'full', bad: !!card && (card.expired || !!card.error), words }
}))
const inGame = game => route.value.page === 'game' && route.value.game === game ? 'page' : undefined
const activeArchive = computed(() => route.value.page === 'game' && archiveOf(route.value.game))

async function refresh() {
  const archive = activeArchive.value
  await refreshPage()
  if (!archive && state.user && !state.error) toast.success('已读取最新的缓存', { description: '没有重新采集。需要最新数据时，在游戏页点“同步”。' })
}
const keydown = event => {
  if ((event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey && event.key?.toLowerCase() === 'k') { event.preventDefault(); searching.value = !searching.value }
}
const stop = subscribeSessionInvalidation(() => { updating.value = searching.value = false })
onMounted(() => addEventListener('keydown', keydown))
onBeforeUnmount(() => { removeEventListener('keydown', keydown); stop(); delete document.documentElement.dataset.page })
// Sheets and dialogs are outside this component, so the game's own colours are set on the page itself.
watch(() => route.value.page === 'game' ? route.value.game : '', game => { if (game) document.documentElement.dataset.page = game; else delete document.documentElement.dataset.page }, { immediate: true })
// A new page starts at its top, and a screen reader starts reading there. Changing a tab or a filter does neither.
watch(() => `${route.value.page}:${route.value.page === 'game' ? route.value.game : ''}`, () => { scrollTo({ top: 0, behavior: 'instant' }); main.value?.focus({ preventScroll: true }) }, { flush: 'post' })
const TOOL = 'text-muted-foreground hover:text-foreground hover:bg-muted focus-visible:ring-ring/50 grid size-9 place-items-center rounded-lg outline-none focus-visible:ring-3 disabled:opacity-50 pointer-coarse:size-11'
const LINK = 'group/link text-muted-foreground hover:text-foreground aria-[current=page]:text-foreground focus-visible:ring-ring/50 relative flex flex-col items-center justify-center gap-1 rounded-xl text-xs outline-none focus-visible:ring-3 aria-[current=page]:font-semibold'
</script>

<template>
  <TooltipProvider>
    <div class="min-h-dvh md:pl-[5.25rem]">
      <a href="#main" class="bg-primary text-primary-foreground fixed top-2 left-2 z-50 -translate-y-16 rounded-md px-3 py-2 focus:translate-y-0" @click.prevent="main.focus()">跳到正文</a>

      <div data-slot="side-bar" class="bg-sidebar fixed inset-y-0 left-0 z-30 hidden w-[5.25rem] flex-col items-center gap-1 overflow-y-auto border-r px-2 py-4 [scrollbar-width:none] md:flex">
        <a href="#/" class="focus-visible:ring-ring/50 mb-2 rounded-lg p-1.5 outline-none focus-visible:ring-3" aria-label="游戏管家"><Logo class="size-7" /></a>
        <nav aria-label="页面" class="flex w-full flex-col gap-1">
          <a v-for="item in PAGES" :key="item.page" :href="item.href" :aria-current="current(item.page)" :class="LINK" class="py-1.5"><i class="bg-foreground absolute inset-y-3 -left-2 hidden w-[3px] rounded-r-full group-aria-[current=page]/link:block" /><span class="group-hover/link:bg-muted group-aria-[current=page]/link:bg-muted grid h-8 w-10 place-items-center rounded-lg"><component :is="item.icon" class="size-5" aria-hidden="true" /></span>{{ item.label }}</a>
          <hr class="mx-auto my-1.5 w-8" />
          <a v-for="game in games" :key="game.game_id" :href="gameAddress(game.game_id)" :aria-current="inGame(game.game_id)" :class="[LINK, 'line-' + game.game_id]" class="py-1.5"><i class="absolute inset-y-3 -left-2 hidden w-[3px] rounded-r-full bg-(--line) group-aria-[current=page]/link:block" />
            <span class="relative"><Ring :value="game.value" :max="game.max" :muted="game.old"><LineBadge :game="game.game_id" size="lg" /></Ring><i v-if="game.bad || game.full" class="border-sidebar absolute top-0 right-0 size-3 rounded-full border-2" :class="game.bad ? 'bg-destructive' : 'bg-(--line)'" /></span>
            {{ game.display_name }}<span class="sr-only">，{{ game.words }}</span></a>
          <hr class="mx-auto my-1.5 w-8" />
          <a v-for="game in ARCHIVES" :key="game.game_id" :href="gameAddress(game.game_id)" :aria-label="game.display_name" :title="game.display_name + ' · 抽卡档案'" :aria-current="inGame(game.game_id)" :class="[LINK, 'line-' + game.game_id]" class="py-1.5">
            <i class="absolute inset-y-3 -left-2 hidden w-[3px] rounded-r-full bg-(--line) group-aria-[current=page]/link:block" />
            <LineBadge :game="game.game_id" size="lg" />{{ game.short || game.display_name }}
          </a>
        </nav>
        <div class="mt-auto flex w-full flex-col items-center gap-1 pt-3">
          <div class="grid grid-cols-2 gap-0.5">
            <button type="button" :class="TOOL" aria-label="搜索" title="搜索页面、角色、活动" aria-haspopup="dialog" :aria-keyshortcuts="macKeys ? 'Meta+K' : 'Control+K'" @click="searching = true"><SearchIcon class="size-[18px]" /></button>
            <button type="button" :class="TOOL" :aria-label="refreshing ? '正在读取' : '更新显示'" title="更新显示：重新读取缓存" :disabled="refreshing" :aria-busy="refreshing || undefined" @click="refresh"><RefreshCwIcon class="size-[18px]" :class="refreshing && 'animate-spin'" /></button>
            <button type="button" :class="TOOL" :aria-label="`外观：${MODES[themeMode][0]}，点击切换`" :title="`外观：${MODES[themeMode][0]}`" @click="setThemeMode(nextThemeMode())"><component :is="MODES[themeMode][1]" class="size-[18px]" /></button>
            <DropdownMenu>
              <DropdownMenuTrigger as-child><button type="button" :class="TOOL" aria-label="我的" title="我的"><EllipsisIcon class="size-[18px]" /></button></DropdownMenuTrigger>
              <DropdownMenuContent side="right" align="end" class="w-56">
                <DropdownMenuGroup><DropdownMenuLabel>外观</DropdownMenuLabel>
                  <DropdownMenuRadioGroup :model-value="themeMode" @update:model-value="setThemeMode"><DropdownMenuRadioItem v-for="([label, icon], mode) in MODES" :key="mode" :value="mode"><component :is="icon" />{{ label }}</DropdownMenuRadioItem></DropdownMenuRadioGroup>
                </DropdownMenuGroup>
                <DropdownMenuSeparator />
                <DropdownMenuGroup>
                  <DropdownMenuItem @select="go('#/sessions')"><MonitorSmartphoneIcon />登录会话</DropdownMenuItem>
                  <DropdownMenuItem v-if="isAdmin" @select="updating = true"><DownloadIcon />系统更新</DropdownMenuItem>
                </DropdownMenuGroup>
                <DropdownMenuSeparator />
                <DropdownMenuGroup><DropdownMenuItem :disabled="signingOut" @select="signOut"><LogOutIcon />退出登录</DropdownMenuItem></DropdownMenuGroup>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
          <a href="#/accounts" :aria-current="current('accounts')" :class="LINK" class="w-full py-1.5"><i class="bg-foreground absolute inset-y-3 -left-2 hidden w-[3px] rounded-r-full group-aria-[current=page]/link:block" /><span class="group-hover/link:bg-muted group-aria-[current=page]/link:bg-muted grid h-8 w-10 place-items-center rounded-lg"><CircleUserRoundIcon class="size-5" aria-hidden="true" /></span>账号</a>
        </div>
      </div>

      <main id="main" ref="main" tabindex="-1" class="relative min-w-0 pb-28 outline-none md:pb-14">
        <!-- On a phone these stand over the page's picture. -->
        <div class="absolute top-2.5 right-3 z-20 flex gap-1.5 md:hidden" :class="['today', 'game'].includes(route.page) && 'on-art'">
          <button v-for="[label, icon, run] in [['搜索', SearchIcon, () => searching = true], [refreshing ? '正在读取' : '更新显示', RefreshCwIcon, refresh]]" :key="label" type="button" class="bg-background/60 text-foreground grid size-11 place-items-center rounded-full border backdrop-blur" :class="['today', 'game'].includes(route.page) && 'border-white/15 bg-black/35'" :aria-label="label" :disabled="icon === RefreshCwIcon && refreshing" @click="run"><component :is="icon" class="size-5" :class="icon === RefreshCwIcon && refreshing && 'animate-spin'" /></button>
          <DropdownMenu>
            <DropdownMenuTrigger as-child><button type="button" class="bg-background/60 text-foreground grid size-11 place-items-center rounded-full border backdrop-blur" :class="['today', 'game'].includes(route.page) && 'border-white/15 bg-black/35'" aria-label="我的"><EllipsisIcon class="size-5" /></button></DropdownMenuTrigger>
            <DropdownMenuContent align="end" class="w-48">
              <DropdownMenuItem @select="setThemeMode(nextThemeMode())"><component :is="MODES[themeMode][1]" />外观：{{ MODES[themeMode][0] }}</DropdownMenuItem>
              <DropdownMenuItem @select="go('#/sessions')"><MonitorSmartphoneIcon />登录会话</DropdownMenuItem>
              <DropdownMenuItem v-if="isAdmin" @select="updating = true"><DownloadIcon />系统更新</DropdownMenuItem>
              <DropdownMenuSeparator /><DropdownMenuItem :disabled="signingOut" @select="signOut"><LogOutIcon />退出登录</DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
        <div v-if="state.error" class="wrap pt-16 md:pt-6"><Notice tone="error">{{ state.error }}</Notice></div>
        <slot />
      </main>

      <nav aria-label="主导航" class="bg-sidebar fixed inset-x-0 bottom-0 z-30 grid grid-cols-7 border-t pb-[env(safe-area-inset-bottom)] md:hidden">
        <a v-for="item in PAGES" :key="item.page" :href="item.href" :aria-current="current(item.page)" :class="LINK" class="aria-[current=page]:border-foreground h-[4.25rem] rounded-none border-t-[3px] border-transparent"><component :is="item.icon" class="size-5" aria-hidden="true" />{{ item.short || item.label }}</a>
        <a v-for="game in games" :key="game.game_id" :href="gameAddress(game.game_id)" :aria-current="inGame(game.game_id)" :class="[LINK, 'line-' + game.game_id]" class="h-[4.25rem] gap-0.5 rounded-none border-t-[3px] border-transparent aria-[current=page]:border-(--line)"><span class="relative"><Ring :value="game.value" :max="game.max" :muted="game.old" :size="36" :stroke="3"><LineBadge :game="game.game_id" /></Ring><i v-if="game.bad || game.full" class="border-sidebar absolute top-0 right-0 size-2.5 rounded-full border-2" :class="game.bad ? 'bg-destructive' : 'bg-(--line)'" /></span>{{ game.display_name }}<span class="sr-only">，{{ game.words }}</span></a>
        <DropdownMenu>
          <DropdownMenuTrigger as-child>
            <button type="button" :aria-current="activeArchive ? 'page' : undefined" :class="[LINK, activeArchive && 'line-' + activeArchive.game_id]" class="h-[4.25rem] rounded-none border-t-[3px] border-transparent aria-[current=page]:border-(--line)">
              <LineBadge v-if="activeArchive" :game="activeArchive.game_id" /><BookOpenIcon v-else class="size-5" aria-hidden="true" />档案
            </button>
          </DropdownMenuTrigger>
          <DropdownMenuContent side="top" align="end" class="w-52">
            <DropdownMenuLabel>抽卡档案</DropdownMenuLabel>
            <DropdownMenuItem v-for="game in ARCHIVES" :key="game.game_id" class="min-h-11 gap-3 aria-[current=page]:bg-muted" :aria-current="inGame(game.game_id)" @select="go(gameAddress(game.game_id))">
              <LineBadge :game="game.game_id" />{{ game.display_name }}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
        <a href="#/accounts" :aria-current="current('accounts')" :class="LINK" class="aria-[current=page]:border-foreground h-[4.25rem] rounded-none border-t-[3px] border-transparent"><CircleUserRoundIcon class="size-5" aria-hidden="true" />账号</a>
      </nav>
      <SearchPalette v-model:open="searching" />
      <SystemUpdateDialog v-if="updating && isAdmin" @close="updating = false" />
    </div>
  </TooltipProvider>
</template>
