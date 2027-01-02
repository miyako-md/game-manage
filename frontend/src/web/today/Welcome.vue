<script setup>
import { ArrowRightIcon } from '@lucide/vue'
import LineBadge from '@/components/LineBadge.vue'
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { ARCHIVES, GAMES } from '@/app/games.js'
import { gameAddress } from '@/app/router.js'
/** Someone with no connected accounts can still use their draw archives. */
const POSITIONS = { wuthering_waves: 'object-[62%_42%]', nte: 'object-[50%_24%]', endfield: 'object-[60%_40%]' }
</script>
<template>
  <section class="on-art relative flex min-h-[calc(100svh-4.25rem)] items-end overflow-hidden bg-[#090c0f] md:min-h-svh" aria-labelledby="welcome">
    <div class="absolute inset-0 grid gap-[3px] max-md:bottom-[44%] max-md:grid-rows-3 md:grid-cols-3" aria-hidden="true"><span v-for="game in GAMES" :key="game.game_id" class="relative overflow-hidden"><Picture :candidates="[heroArt(game.game_id)]" class="absolute inset-0 size-full object-cover" :class="POSITIONS[game.game_id]" eager /></span></div>
    <div class="relative w-full bg-[linear-gradient(0deg,#090c0f_34%,rgb(9_12_15/0.82)_64%,transparent)] pt-24 pb-10 md:pt-[12.5rem] md:pb-[3.75rem]"><div class="wrap">
      <h1 id="welcome" class="title text-4xl leading-[1.16] md:text-[clamp(2.25rem,4.8vw,4rem)]">先连接一款游戏</h1>
      <p class="mt-2.5 mb-6 max-w-[32em] text-[17px] leading-relaxed text-white/90">连接后，这里会告诉你哪款游戏的体力快满、今天还差什么、哪些活动快截止。</p>
      <div class="flex flex-wrap gap-3"><a v-for="game in GAMES" :key="game.game_id" :href="`#/accounts?login=${game.game_id}`" class="focus-visible:ring-ring flex min-h-[3.625rem] items-center gap-3 rounded-xl border border-[color-mix(in_oklab,var(--line)_55%,rgb(255_255_255/0.14))] bg-[rgb(20_25_31/0.9)] pr-5 pl-3 font-semibold transition-[background,transform] outline-none hover:-translate-y-0.5 hover:bg-[rgb(34_42_52/0.96)] focus-visible:ring-3 max-md:w-full" :class="'line-' + game.game_id"><LineBadge :game="game.game_id" size="lg" />连接{{ game.display_name }}<ArrowRightIcon class="size-[18px] max-md:ml-auto" aria-hidden="true" /></a></div>
      <div class="mt-6 flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-white/15 pt-4">
        <p class="text-sm text-white/80 max-md:w-full">抽卡档案无需绑定游戏账号</p>
        <a v-for="game in ARCHIVES" :key="game.game_id" :href="gameAddress(game.game_id)" :aria-label="game.display_name + '抽卡档案'" class="focus-visible:ring-ring inline-flex min-h-11 items-center gap-2 rounded-lg text-sm font-medium outline-none hover:underline focus-visible:ring-3">
          <LineBadge :game="game.game_id" />{{ game.short || game.display_name }}<ArrowRightIcon class="size-4" aria-hidden="true" />
        </a>
      </div>
    </div></div>
  </section>
</template>
