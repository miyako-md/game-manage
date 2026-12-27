<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { lazyPage } from '@/app/lazy-page.js'
import { linkedGameOf } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import GameCards from './GameCards.vue'
import CheckinSettings from './CheckinSettings.vue'
import GameLogin from './GameLogin.vue'
import QqBinding from './QqBinding.vue'
import SitePanel from './SitePanel.vue'
import SklandConnect from './SklandConnect.vue'
const SiteAdmin = lazyPage(() => import('./admin/SiteAdmin.vue'))
const { isAdmin, route, replaceQuery } = useWorkspace()
// #/accounts?login=<game> opens the form and ?focus=skland leads to the Skland panel, so that other pages can link to them.
const wanted = computed(() => route.value.query.get('login') || '')
const adding = computed(() => route.value.query.has('login') && (!wanted.value || !!linkedGameOf(wanted.value)))
const form = ref(null), skland = ref(null), checkin = ref(null)
const show = async part => { await nextTick(); const place = part.value?.$el; place?.scrollIntoView({ block: 'start' }); place?.focus({ preventScroll: true }) }
function login(game) { replaceQuery({ login: game, focus: '' }); show(form) }
watch(() => route.value.query.get('focus'), focus => { if (focus === 'skland') show(skland) }, { immediate: true, flush: 'post' })
</script>
<template>
  <div class="wrap flex flex-col gap-6 pt-16 md:pt-10">
    <header><h1 class="title text-[2rem] leading-[1.18] tracking-[-0.02em] md:text-[2.5rem]">账号</h1><p class="text-muted-foreground mt-1 text-[14.5px]">游戏登录、QQ 机器人和网站设置</p></header>
    <GameLogin v-if="adding" ref="form" tabindex="-1" class="panel w-full max-w-2xl scroll-mt-6 px-5 py-4 outline-none" :wanted="wanted" @done="replaceQuery({ login: '' })" @close="replaceQuery({ login: '' })" />
    <GameCards @login="login" @skland="show(skland)" />
    <CheckinSettings ref="checkin" />
    <div class="grid gap-3.5 md:gap-[18px] lg:grid-cols-2"><QqBinding @unlinked="checkin?.refresh()" /><SitePanel /><SklandConnect ref="skland" tabindex="-1" class="scroll-mt-6 outline-none lg:col-span-2" /></div>
    <SiteAdmin v-if="isAdmin" />
  </div>
</template>
