<script setup>
import { computed, ref } from 'vue'
import { CheckIcon, RefreshCwOffIcon, TriangleAlertIcon, UnplugIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import LineBadge from '@/components/LineBadge.vue'
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { gameAddress } from '@/app/router.js'
import { useWorkspace } from '@/app/workspace.js'
import ManageSheet from './ManageSheet.vue'
import { gameCards } from './model.js'

/** The three games: whose account each shows and whether it works. What can be done with it is in the sheet. */
const emit = defineEmits(['login', 'skland'])
const { state, cards, now } = useWorkspace()
const games = computed(() => gameCards(state.accounts, cards.value, now.value)), managed = ref(''), grid = ref(null)
const BADGES = { ok: ['正常', CheckIcon], none: ['还没连接', UnplugIcon], expired: ['授权过期', TriangleAlertIcon], failed: ['同步失败', RefreshCwOffIcon] }
const MAIN = 'bg-(--line) text-(--line-on) hover:bg-[color-mix(in_oklab,var(--line)_86%,#fff)]'
const bad = card => ['expired', 'failed'].includes(card.state)
const repair = card => card.repair === 'skland' ? emit('skland') : emit('login', card.game)
</script>
<template>
  <div ref="grid" class="grid gap-3.5 md:gap-[18px] md:grid-cols-2 lg:grid-cols-3">
    <section v-for="card in games" :key="card.game" class="panel flex flex-col overflow-hidden" :class="['line-' + card.game, bad(card) && 'border-[color-mix(in_oklab,var(--now)_45%,var(--border))]']" :aria-label="card.title">
      <div class="relative h-[8.5rem] shrink-0 bg-[#0c0f12]"><Picture :candidates="[heroArt(card.game)]" class="absolute inset-0 size-full object-cover object-[50%_30%]" :class="card.state === 'none' && 'brightness-[.65] grayscale'" eager /><i class="from-card absolute inset-0 bg-linear-to-t to-transparent to-55%" /><LineBadge :game="card.game" size="xl" class="border-card absolute -bottom-[26px] left-5 z-10 size-[68px] border-[3px] shadow-lg" :class="card.state === 'none' && 'brightness-[.65] grayscale'" /></div>
      <div class="flex flex-1 flex-col items-start px-5 pt-[34px] pb-5">
        <template v-if="state.loading && !state.accounts.length"><p class="text-sm font-semibold text-(--line-text)">{{ card.title }}</p><Skeleton class="mt-3 h-6 w-40" /><Skeleton class="mt-3 h-4 w-28" /></template>
        <template v-else>
          <div class="flex w-full items-center justify-between gap-2"><p class="text-sm font-semibold text-(--line-text)">{{ card.title }}</p><p class="flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[12.5px] font-semibold" :class="card.state === 'ok' ? 'bg-[color-mix(in_oklab,var(--line)_15%,transparent)] text-(--line-text)' : card.state === 'none' ? 'bg-muted text-muted-foreground' : 'text-now bg-[color-mix(in_oklab,var(--now)_14%,transparent)]'"><component :is="BADGES[card.state][1]" class="size-3.5" aria-hidden="true" />{{ BADGES[card.state][0] }}</p></div>
          <h2 class="mt-1.5 text-[21px] leading-[1.35] font-semibold [overflow-wrap:anywhere]">{{ card.name }}</h2>
          <p v-if="card.about" class="text-muted-foreground mt-0.5 text-[13.5px]">{{ card.about }}</p>
          <p class="mt-2.5 text-[13.5px]" :class="bad(card) ? 'text-now' : 'text-muted-foreground'">{{ card.note }}</p>
          <ul v-if="card.state !== 'none'" class="mt-3 flex flex-wrap gap-1.5 text-[13px]" aria-label="授权"><li v-for="source in card.sources" :key="source.provider" class="flex items-center gap-1.5 rounded-md border px-2 py-0.5" :class="source.state === 'missing' && 'text-muted-foreground border-dashed'"><CheckIcon v-if="source.state === 'ok'" class="size-3.5 text-(--line-text)" aria-hidden="true" /><TriangleAlertIcon v-else-if="source.state === 'broken'" class="text-now size-3.5" aria-hidden="true" /><UnplugIcon v-else class="size-3.5" aria-hidden="true" /><span>{{ source.name }}{{ source.count > 1 ? ` ${source.count} 个` : '' }}<span v-if="source.gives" class="text-muted-foreground">，{{ source.state === 'missing' ? '还没连接' : source.gives }}</span></span></li></ul>
          <div class="mt-auto flex flex-wrap gap-2 pt-[18px]">
            <Button v-if="card.state === 'none'" :class="MAIN" @click="emit('login', card.game)">连接{{ card.title }}</Button>
            <Button v-else-if="card.state === 'expired'" :class="MAIN" @click="repair(card)">{{ card.repair === 'skland' ? '重新连接' : '重新授权' }}</Button>
            <Button v-else-if="card.state === 'failed'" as="a" :class="MAIN" :href="gameAddress(card.game)">去{{ card.title }}页同步</Button>
            <Button v-if="card.accounts.length" variant="outline" class="bg-muted" aria-haspopup="dialog" @click="managed = card.game">管理登录<span class="sr-only">，{{ card.title }}</span></Button>
          </div>
        </template>
      </div>
    </section>
    <ManageSheet :card="games.find(card => card.game === managed) || null" @close="managed = ''" @login="game => emit('login', game)" @skland="emit('skland')" @emptied="game => grid.querySelector(`.line-${game} button`)?.focus()" />
  </div>
</template>
