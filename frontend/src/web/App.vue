<script setup>
import { computed, onBeforeUnmount, onMounted, watch } from 'vue'
import 'vue-sonner/style.css'
import { followSystem, themeMode } from '../theme.js'
import { Button } from '@/components/ui/button'
import { Toaster } from '@/components/ui/sonner'
import { Spinner } from '@/components/ui/spinner'
import { gameOf } from '@/app/games.js'
import { lazyPage } from '@/app/lazy-page.js'
import { createWorkspace, provideWorkspace } from '@/app/workspace.js'
import AppShell from '@/shell/AppShell.vue'
import ConfirmDialog from '@/shell/ConfirmDialog.vue'
import SignIn from '@/shell/SignIn.vue'
import EventSheet from '@/calendar/EventSheet.vue'

const PAGES = {
  today: ['今日', lazyPage(() => import('@/today/TodayPage.vue'))], calendar: ['活动日历', lazyPage(() => import('@/calendar/CalendarPage.vue'))],
  accounts: ['账号', lazyPage(() => import('@/accounts/AccountsPage.vue'))], game: ['', lazyPage(() => import('@/game/GamePage.vue'))],
}
const workspace = provideWorkspace(createWorkspace()), { state, route, user, signingOut } = workspace
const page = computed(() => PAGES[route.value.page])
watch([page, () => route.value.game, user], () => {
  document.title = [user.value ? page.value[0] || gameOf(route.value.game).display_name : '登录', '游戏管家'].join(' · ')
}, { immediate: true })
onBeforeUnmount(followSystem())
onMounted(workspace.enter)
</script>

<template>
  <!-- Private pages exist only while someone is signed in, and start over with another user. -->
  <template v-if="state.user">
    <AppShell :key="user"><component :is="page[1]" :key="route.page === 'game' ? route.game : route.page" /></AppShell>
    <EventSheet />
  </template>
  <main v-else-if="!state.ready || signingOut" class="flex min-h-dvh items-center justify-center gap-2.5" role="status"><Spinner />{{ signingOut ? '正在退出' : '正在加载' }}</main>
  <main v-else-if="state.logoutFailed" class="mx-auto flex min-h-dvh max-w-md flex-col items-start justify-center gap-4 px-6">
    <h1 class="text-2xl font-semibold">退出登录未完成</h1><p role="alert">本页的数据已经清空，但服务器没有确认退出，这台设备可能仍处于登录状态。</p><Button @click="workspace.signOut">重试退出</Button>
  </main>
  <SignIn v-else :notice="state.error" @done="workspace.enter" />
  <ConfirmDialog /><Toaster position="top-center" :theme="themeMode === 'auto' ? 'system' : themeMode" />
</template>
