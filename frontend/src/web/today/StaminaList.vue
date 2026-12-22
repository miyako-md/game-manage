<script setup>
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import Meter from '@/components/Meter.vue'
import { gameOf } from '@/app/games.js'
import { gameAddress } from '@/app/router.js'
import { readAt } from '@/app/format.js'
defineProps({ cards: { type: Array, required: true }, now: { type: Number, required: true } })
const near = card => card.stamina.state === 'filling' && card.stamina.percent >= 90
</script>
<template>
  <Block title="体力">
    <ul>
      <li v-for="card in cards" :key="card.game_id" class="border-b py-3 first:pt-1">
        <div class="flex items-center gap-2.5"><LineBadge :game="card.game_id" /><a :href="gameAddress(card.game_id)" class="focus-visible:ring-ring/50 shrink-0 rounded-sm font-medium underline-offset-4 outline-none hover:underline focus-visible:ring-3">{{ card.display_name }}</a><span class="text-muted-foreground truncate text-[13px]">{{ [card.summary.nickname || card.entry.name, card.summary.level != null && `${card.summary.level} 级`].filter(Boolean).join(' · ') }}</span></div>
        <template v-if="card.stamina.state !== 'none'">
          <div class="mt-2 flex items-baseline justify-between gap-3"><p :class="card.stamina.state === 'old' && 'text-muted-foreground'"><b class="text-2xl font-semibold">{{ card.stamina.value ?? '—' }}</b><span class="text-muted-foreground"> / {{ card.stamina.maximum ?? '—' }} {{ gameOf(card.game_id).resource }}</span></p><span class="text-right text-[13px]" :class="card.stamina.state === 'full' || near(card) ? 'text-now font-medium' : 'text-muted-foreground'">{{ near(card) ? '接近回满，' : '' }}{{ card.stamina.text }}</span></div>
          <Meter class="mt-1.5" :value="card.stamina.value" :max="card.stamina.maximum" :game="card.game_id" :label="gameOf(card.game_id).resource" :class="card.stamina.state === 'old' && 'opacity-45'" />
        </template>
        <p v-else class="text-muted-foreground mt-2 text-[13px]">理智来自森空岛档案。<Button as="a" href="#/accounts?focus=skland" variant="link" size="sm" class="h-auto px-0">连接森空岛</Button></p>
        <p class="text-muted-foreground mt-1.5 text-xs">{{ card.summary.fetchedAt ? `读取于 ${readAt(card.summary.fetchedAt, now)}` : '尚未同步' }}</p>
      </li>
    </ul>
  </Block>
</template>
