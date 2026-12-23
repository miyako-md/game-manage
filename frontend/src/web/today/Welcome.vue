<script setup>
import { ArrowRightIcon } from '@lucide/vue'
import LineBadge from '@/components/LineBadge.vue'
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { GAMES } from '@/app/games.js'
const POSITIONS = { wuthering_waves: 'object-[64%_40%]', nte: 'object-[50%_20%]', endfield: 'object-[72%_40%]' }
</script>
<template>
  <section class="flex flex-col gap-5">
    <div><h2 class="title text-2xl md:text-3xl">先连接一款游戏</h2><p class="text-muted-foreground mt-1.5 max-w-[42em] text-[15px]">连接后，这里会告诉你哪款游戏的体力快满、今天还差什么、哪些活动快截止。</p></div>
    <div class="grid gap-3 md:grid-cols-3 md:gap-4">
      <a v-for="game in GAMES" :key="game.game_id" :href="`#/accounts?login=${game.game_id}`" class="panel group/card on-art focus-visible:ring-ring/50 relative isolate flex h-40 items-end overflow-hidden bg-[#0b0e12] outline-none focus-visible:ring-3 md:h-80" :class="'line-' + game.game_id">
        <Picture :candidates="[heroArt(game.game_id)]" class="absolute inset-0 -z-10 size-full object-cover transition-transform duration-500 group-hover/card:scale-[1.04]" :class="POSITIONS[game.game_id]" eager /><span class="absolute inset-0 -z-10 bg-linear-to-t from-black/85 to-transparent to-65%" />
        <span class="flex w-full items-center gap-3 p-4 text-lg font-semibold"><LineBadge :game="game.game_id" size="lg" />连接{{ game.display_name }}<ArrowRightIcon class="ml-auto size-5" aria-hidden="true" /></span>
      </a>
    </div>
  </section>
</template>
