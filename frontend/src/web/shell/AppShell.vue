<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { CalendarRangeIcon, CircleUserRoundIcon, ChevronsUpDownIcon, DownloadIcon, Gamepad2Icon, ListOrderedIcon, LogOutIcon, MonitorIcon, MonitorSmartphoneIcon, MoonIcon, PlusIcon, RefreshCwIcon, SearchIcon, SunIcon, Undo2Icon, UserRoundIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { nextThemeMode, setThemeMode, themeMode } from '../../theme.js'
import { subscribeSessionInvalidation } from '../../http-client.js'
import { readView } from '../../workspace-view.js'
import { Button } from '@/components/ui/button'
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel, DropdownMenuRadioGroup, DropdownMenuRadioItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Sidebar, SidebarContent, SidebarFooter, SidebarGroup, SidebarGroupContent, SidebarGroupLabel, SidebarHeader, SidebarInset, SidebarMenu, SidebarMenuButton, SidebarMenuItem, SidebarProvider, SidebarTrigger } from '@/components/ui/sidebar'
import { lazyPage } from '@/app/lazy-page.js'
import { gameAddress } from '@/app/router.js'
import { gameOf } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import LineBadge from '@/components/LineBadge.vue'
import Notice from '@/components/Notice.vue'
import Logo from './Logo.vue'
import SearchPalette from './SearchPalette.vue'

const SystemUpdateDialog = lazyPage(() => import('./SystemUpdateDialog.vue'))
const { state, route, user, cards, isAdmin, refreshing, refreshPage, signOut, signingOut, go } = useWorkspace()
const PAGES = [{ page: 'today', href: '#/', label: '今日', icon: ListOrderedIcon }, { page: 'calendar', href: '#/calendar', label: '活动日历', short: '日历', icon: CalendarRangeIcon }, { page: 'accounts', href: '#/accounts', label: '账号', icon: UserRoundIcon }]
const MODES = { light: ['浅色', SunIcon], dark: ['深色', MoonIcon], auto: ['跟随系统', MonitorIcon] }
const searching = ref(false), updating = ref(false), main = ref(null)
const current = page => route.value.page === page ? 'page' : undefined
// During the trial this page is /next.html and the current site is /; afterwards the old one moves (build_frontend.py).
const isTrial = location.pathname === '/next.html'
const lastGame = computed(() => route.value.game && route.value.page === 'game' ? route.value.game
  : [readView(user.value, 'last'), cards.value[0]?.game_id].find(gameOf) || 'wuthering_waves')
const tabs = computed(() => [PAGES[0], PAGES[1], { page: 'game', href: gameAddress(lastGame.value), label: '游戏', icon: Gamepad2Icon }, PAGES[2]])
const macKeys = /Mac|iPhone|iPad/.test(navigator.platform || '')

async function refresh() {
  await refreshPage()
  if (state.user && !state.error) toast.success('已读取最新的缓存', { description: '没有重新采集。需要最新数据时，在游戏页点“同步”。' })
}
const keydown = event => {
  if ((event.ctrlKey || event.metaKey) && !event.altKey && !event.shiftKey && event.key?.toLowerCase() === 'k') { event.preventDefault(); searching.value = !searching.value }
}
const stop = subscribeSessionInvalidation(() => { updating.value = searching.value = false })
onMounted(() => addEventListener('keydown', keydown))
onBeforeUnmount(() => { removeEventListener('keydown', keydown); stop() })
// A new page starts at its top, and a screen reader starts reading there. Changing a tab or a filter does neither.
watch(() => `${route.value.page}:${route.value.page === 'game' ? route.value.game : ''}`, () => { scrollTo({ top: 0, behavior: 'instant' }); main.value?.$el?.focus({ preventScroll: true }) }, { flush: 'post' })
</script>

<template>
  <SidebarProvider>
    <a href="#main" class="bg-primary text-primary-foreground fixed top-2 left-2 z-50 -translate-y-16 rounded-md px-3 py-2 focus:translate-y-0" @click.prevent="main.$el.focus()">跳到正文</a>
    <Sidebar collapsible="icon">
      <SidebarHeader class="h-14 justify-center px-3"><a href="#/" class="flex items-center gap-2.5 overflow-hidden rounded-md font-semibold whitespace-nowrap"><Logo class="size-6 shrink-0" /><span class="text-base group-data-[collapsible=icon]:hidden">游戏管家</span></a></SidebarHeader>
      <SidebarContent>
        <nav aria-label="页面" class="contents">
          <SidebarGroup><SidebarGroupContent><SidebarMenu>
            <SidebarMenuItem v-for="item in PAGES" :key="item.page"><SidebarMenuButton as-child :is-active="!!current(item.page)" :tooltip="item.label"><a :href="item.href" :aria-current="current(item.page)"><component :is="item.icon" /><span>{{ item.label }}</span></a></SidebarMenuButton></SidebarMenuItem>
          </SidebarMenu></SidebarGroupContent></SidebarGroup>
          <SidebarGroup>
            <SidebarGroupLabel>我的游戏</SidebarGroupLabel>
            <SidebarGroupContent><SidebarMenu>
              <SidebarMenuItem v-for="card in cards" :key="card.game_id">
                <SidebarMenuButton as-child size="lg" :is-active="!!current('game') && route.game === card.game_id" :tooltip="card.display_name">
                  <a :href="gameAddress(card.game_id)" :aria-current="route.game === card.game_id ? current('game') : undefined" class="group-data-[collapsible=icon]:justify-center">
                    <LineBadge :game="card.game_id" />
                    <span class="flex min-w-0 flex-1 items-baseline justify-between gap-2 group-data-[collapsible=icon]:hidden"><span>{{ card.display_name }}</span>
                      <span v-if="card.expired" class="text-destructive text-[13px]">授权过期</span>
                      <span v-else-if="card.stamina.state !== 'none' && card.stamina.value != null" class="text-muted-foreground text-[13px]"><span class="sr-only">{{ gameOf(card.game_id).resource }}</span><b class="font-medium" :class="card.stamina.state === 'full' ? 'text-now' : card.stamina.state === 'old' ? '' : 'text-foreground'">{{ card.stamina.value }}</b> / {{ card.stamina.maximum ?? '—' }}</span>
                    </span>
                  </a>
                </SidebarMenuButton>
              </SidebarMenuItem>
              <SidebarMenuItem v-if="!cards.length && !state.loading"><SidebarMenuButton as-child tooltip="添加游戏授权"><a href="#/accounts"><PlusIcon /><span>添加游戏授权</span></a></SidebarMenuButton></SidebarMenuItem>
            </SidebarMenu></SidebarGroupContent>
          </SidebarGroup>
        </nav>
      </SidebarContent>
      <SidebarFooter>
        <DropdownMenu>
          <DropdownMenuTrigger as-child><SidebarMenuButton size="lg" tooltip="我的"><CircleUserRoundIcon class="size-5!" /><span class="flex flex-1 flex-col group-data-[collapsible=icon]:hidden"><span>我的</span><span v-if="isAdmin" class="text-muted-foreground text-xs">管理员</span></span><ChevronsUpDownIcon class="group-data-[collapsible=icon]:hidden" /></SidebarMenuButton></DropdownMenuTrigger>
          <DropdownMenuContent side="top" align="start" class="w-56">
            <DropdownMenuGroup><DropdownMenuLabel>外观</DropdownMenuLabel>
              <DropdownMenuRadioGroup :model-value="themeMode" @update:model-value="setThemeMode"><DropdownMenuRadioItem v-for="([label, icon], mode) in MODES" :key="mode" :value="mode"><component :is="icon" />{{ label }}</DropdownMenuRadioItem></DropdownMenuRadioGroup>
            </DropdownMenuGroup>
            <DropdownMenuSeparator />
            <DropdownMenuGroup>
              <DropdownMenuItem @select="go('#/sessions')"><MonitorSmartphoneIcon />登录会话</DropdownMenuItem>
              <DropdownMenuItem v-if="isAdmin" @select="updating = true"><DownloadIcon />系统更新</DropdownMenuItem>
              <DropdownMenuItem v-if="isTrial" as-child><a href="/"><Undo2Icon />回到原界面</a></DropdownMenuItem>
            </DropdownMenuGroup>
            <DropdownMenuSeparator />
            <DropdownMenuGroup><DropdownMenuItem :disabled="signingOut" @select="signOut"><LogOutIcon />退出登录</DropdownMenuItem></DropdownMenuGroup>
          </DropdownMenuContent>
        </DropdownMenu>
      </SidebarFooter>
    </Sidebar>

    <SidebarInset id="main" ref="main" tabindex="-1" class="min-w-0 outline-none">
      <header class="bg-background sticky top-0 z-20 flex h-14 items-center gap-2 border-b px-4 md:px-6">
        <SidebarTrigger class="-ml-1.5 hidden md:inline-flex" />
        <a href="#/" class="flex h-11 items-center gap-2 font-semibold md:hidden"><Logo class="size-5" />游戏管家</a>
        <button type="button" class="border-input bg-card text-muted-foreground hover:border-foreground/40 focus-visible:ring-ring/50 ml-2 hidden h-8 w-72 items-center gap-2 rounded-md border px-2.5 text-left outline-none focus-visible:ring-3 md:flex" aria-haspopup="dialog" :aria-keyshortcuts="macKeys ? 'Meta+K' : 'Control+K'" @click="searching = true"><SearchIcon class="size-4" aria-hidden="true" /><span class="flex-1">搜索页面、角色、活动</span><kbd class="text-xs" aria-hidden="true">{{ macKeys ? '⌘ K' : 'Ctrl K' }}</kbd></button>
        <div class="ml-auto flex items-center gap-1">
          <Button variant="ghost" :disabled="refreshing" :aria-busy="refreshing || undefined" @click="refresh"><RefreshCwIcon data-icon="inline-start" :class="refreshing && 'animate-spin'" />{{ refreshing ? '正在读取' : '更新显示' }}</Button>
          <Button variant="ghost" size="icon" class="pointer-coarse:size-11 md:hidden" aria-label="搜索" aria-haspopup="dialog" @click="searching = true"><SearchIcon /></Button>
          <Button variant="ghost" size="icon" class="pointer-coarse:size-11" :aria-label="`外观：${MODES[themeMode][0]}，点击切换`" @click="setThemeMode(nextThemeMode())"><component :is="MODES[themeMode][1]" /></Button>
          <DropdownMenu>
            <DropdownMenuTrigger as-child><Button variant="ghost" size="icon" class="pointer-coarse:size-11 md:hidden" aria-label="我的"><CircleUserRoundIcon /></Button></DropdownMenuTrigger>
            <DropdownMenuContent align="end" class="w-48">
              <DropdownMenuItem @select="go('#/sessions')"><MonitorSmartphoneIcon />登录会话</DropdownMenuItem>
              <DropdownMenuItem v-if="isAdmin" @select="updating = true"><DownloadIcon />系统更新</DropdownMenuItem>
              <DropdownMenuItem v-if="isTrial" as-child><a href="/"><Undo2Icon />回到原界面</a></DropdownMenuItem>
              <DropdownMenuSeparator /><DropdownMenuItem :disabled="signingOut" @select="signOut"><LogOutIcon />退出登录</DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </header>
      <div class="mx-auto flex w-full max-w-[1360px] flex-col gap-6 px-4 pt-6 pb-28 md:px-6 md:pb-12"><Notice v-if="state.error" tone="error">{{ state.error }}</Notice><slot /></div>
    </SidebarInset>

    <nav aria-label="主导航" class="bg-card fixed inset-x-0 bottom-0 z-30 grid grid-cols-4 border-t pb-[env(safe-area-inset-bottom)] md:hidden">
      <a v-for="item in tabs" :key="item.page" :href="item.href" :aria-current="current(item.page)" class="text-muted-foreground aria-[current=page]:text-foreground aria-[current=page]:border-foreground focus-visible:ring-ring/50 flex h-14 flex-col items-center justify-center gap-1 border-t-2 border-transparent text-xs outline-none focus-visible:ring-3 focus-visible:ring-inset aria-[current=page]:font-semibold"><component :is="item.icon" class="size-5" aria-hidden="true" />{{ item.short || item.label }}</a>
    </nav>
    <SearchPalette v-model:open="searching" />
    <SystemUpdateDialog v-if="updating && isAdmin" @close="updating = false" />
  </SidebarProvider>
</template>
