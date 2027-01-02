<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import 'vue-sonner/style.css'
import { followSystem, themeMode } from '../theme.js'
import { Button } from '@/components/ui/button'
import { Toaster } from '@/components/ui/sonner'
import { Spinner } from '@/components/ui/spinner'
import { archiveOf, gameOf } from '@/app/games.js'
import { lazyPage } from '@/app/lazy-page.js'
import { createWorkspace, provideWorkspace } from '@/app/workspace.js'
import AppShell from '@/shell/AppShell.vue'
import ConfirmDialog from '@/shell/ConfirmDialog.vue'
import SignIn from '@/shell/SignIn.vue'
import QqLoginPage from '@/qq-login/QqLoginPage.vue'
import EventSheet from '@/calendar/EventSheet.vue'

const PAGES = {
  today: ['今日', lazyPage(() => import('@/today/TodayPage.vue'))], calendar: ['活动日历', lazyPage(() => import('@/calendar/CalendarPage.vue'))],
  accounts: ['账号', lazyPage(() => import('@/accounts/AccountsPage.vue'))], game: ['', lazyPage(() => import('@/game/GamePage.vue'))],
  archive: ['', lazyPage(() => import('@/game/ArchivePage.vue'))],
}
const workspace = provideWorkspace(createWorkspace()), { state, route, user, signingOut } = workspace
const page = computed(() => route.value.page === 'game' && archiveOf(route.value.game) ? PAGES.archive : PAGES[route.value.page])
const viaLink = computed(() => route.value.page === 'qq-login')
// The same link opened again starts over.
const visit = ref(0)
watch(route, () => { visit.value++ })
watch([page, () => route.value.game, user], () => {
  document.title = [viaLink.value ? '登录游戏' : user.value ? page.value[0] || gameOf(route.value.game).display_name : '登录', '游戏管家'].join(' · ')
}, { immediate: true })
onBeforeUnmount(followSystem())
onMounted(() => { if (!viaLink.value) workspace.enter() })
</script>

<template>
  <!-- A link from the group shows nothing of the site, whoever is signed in to it. -->
  <QqLoginPage v-if="viaLink" :key="visit" :ticket="route.ticket" />
  <!-- Private pages exist only while someone is signed in, and start over with another user. -->
  <template v-else-if="state.user">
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
