<script setup>
import { computed, ref, watch } from 'vue'
import { ArrowRightIcon, TriangleAlertIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import LineBadge from '@/components/LineBadge.vue'
import Meter from '@/components/Meter.vue'
import Picture from '@/components/Picture.vue'
import { heroArt, newestFull, nteArt, sceneArt, wuwaArt, newest } from '@/app/art.js'
import { longDate } from '@/app/format.js'
import { gameOf } from '@/app/games.js'
import { gameAddress } from '@/app/router.js'
import { advice, mostUrgent } from './advice.js'

/** The most urgent game over its own picture, and a card for each game that changes it. */
const props = defineProps({ cards: { type: Array, required: true }, rows: { type: Array, required: true }, now: { type: Number, required: true }, loading: Boolean })
const picked = ref('')
const urgent = computed(() => mostUrgent(props.cards))
watch(() => props.cards.map(card => card.game_id).join(), () => { picked.value = '' })
const chosen = computed(() => props.cards.find(card => card.game_id === picked.value) || urgent.value)
const say = computed(() => advice(chosen.value, props.rows, props.now))
// The figure beside the text; the wide picture of NTE already has its own.
const FIGURES = { wuthering_waves: newestFull, endfield: sceneArt('endfield-figure') }
const PORTRAITS = { wuthering_waves: wuwaArt(newest), nte: nteArt('娜娜莉'), endfield: sceneArt('portrait-endfield') }
const FIT = { wuthering_waves: 'h-[170%] right-[min(4%,calc(47%-36.5rem))] top-[3%] max-md:h-[118%] max-md:right-1/2 max-md:translate-x-1/2', endfield: 'h-[116%] -right-[1%] -top-[3%] max-md:h-[70%] max-md:-right-[14%] max-md:top-0 [mask-image:linear-gradient(90deg,transparent_2%,#000_30%)]' }
</script>
<template>
  <section class="on-art relative isolate overflow-hidden bg-[#0b0e12]" :class="'line-' + chosen.game_id" aria-label="现在最该做的">
    <div v-for="card in cards" :key="card.game_id" class="absolute inset-0 isolate transition-opacity duration-500" :class="card.game_id === chosen.game_id ? 'opacity-100' : 'opacity-0'" aria-hidden="true">
      <Picture :candidates="[heroArt(card.game_id)]" class="absolute inset-0 size-full object-cover" :class="{ wuthering_waves: 'object-[50%_40%]', nte: 'object-[50%_22%]', endfield: 'object-[30%_42%]' }[card.game_id]" eager />
      <div v-if="card.game_id === 'endfield'" class="absolute inset-0 bg-linear-to-r from-transparent from-40% to-[#171d21] to-63% max-md:bg-none" />
      <Picture v-if="FIGURES[card.game_id]" :candidates="[FIGURES[card.game_id]]" class="absolute max-w-none" :class="FIT[card.game_id]" eager />
    </div>
    <div class="absolute inset-0 bg-[linear-gradient(0deg,rgb(11_14_18/0.75),transparent_40%),linear-gradient(90deg,rgb(8_11_15/0.9),rgb(8_11_15/0.66)_34%,rgb(8_11_15/0.14)_64%,transparent_86%)] dark:bg-[linear-gradient(0deg,#0b0e12_0,rgb(11_14_18/0.55)_16%,transparent_44%),linear-gradient(90deg,rgb(8_11_15/0.92),rgb(8_11_15/0.7)_34%,rgb(8_11_15/0.16)_64%,transparent_86%)] max-md:bg-[linear-gradient(0deg,#0b0e12_16%,rgb(11_14_18/0.84)_46%,rgb(11_14_18/0.15)_82%)] dark:max-md:bg-[linear-gradient(0deg,#0b0e12_16%,rgb(11_14_18/0.84)_46%,rgb(11_14_18/0.15)_82%)]" />
    <div class="wrap relative flex flex-col items-start justify-center pt-20 pb-[5.5rem] max-md:min-h-[clamp(28.75rem,74svh,35rem)] max-md:justify-end md:min-h-[clamp(28.75rem,58svh,35rem)] md:pt-8 md:pb-24">
      <p class="absolute top-[22px] rounded-full border border-white/15 bg-black/35 px-3 py-1 text-[13.5px] font-semibold backdrop-blur-sm max-md:top-4">{{ longDate(now).replace('星期', '，星期') }}</p>
      <p class="flex items-center gap-2 text-[15px] font-semibold text-(--line-text)"><LineBadge :game="chosen.game_id" size="sm" class="border-[1.5px] border-(--line)" />{{ chosen.display_name }}</p>
      <h1 class="title mt-2 text-[clamp(1.75rem,8.7vw,2.125rem)] leading-[1.12] tracking-[-0.025em] [text-shadow:0_2px_16px_rgb(0_0_0/0.45)] md:text-[clamp(2.25rem,4.4vw,4rem)]">{{ loading && !chosen.stamina.value ? '正在读取' : say.title }}</h1>
      <p class="mt-3 max-w-[34em] text-[14.5px] leading-[1.55] text-white/90 [text-shadow:0_2px_16px_rgb(0_0_0/0.45)] md:max-w-[min(34em,62%)] md:text-base">{{ say.text }}</p>
      <div class="mt-4 flex flex-wrap items-center gap-x-5 gap-y-3.5 md:mt-6 md:gap-x-7">
        <div v-if="chosen.stamina.value != null" class="min-w-[8.25rem] md:min-w-[10.625rem]" :class="chosen.stamina.state === 'old' && 'opacity-70'"><p class="num flex items-baseline gap-1.5 text-lg leading-none text-white/75 md:text-2xl"><b class="text-[3.375rem] leading-[0.84] font-[inherit] text-white md:text-7xl md:leading-[0.84]">{{ chosen.stamina.value }}</b>/ {{ chosen.stamina.maximum ?? '—' }}</p><Meter class="mt-2" :value="chosen.stamina.value" :max="chosen.stamina.maximum" :game="chosen.game_id" :label="gameOf(chosen.game_id).resource" /></div>
        <Button as="a" size="lg" :href="say.href || gameAddress(chosen.game_id)" class="h-12 rounded-[10px] bg-(--line) px-6 text-[15.5px] font-semibold text-(--line-on) shadow-lg hover:bg-[color-mix(in_oklab,var(--line)_86%,#fff)]">{{ say.action || `查看${chosen.display_name}` }}<ArrowRightIcon data-icon="inline-end" /></Button>
      </div>
    </div>
  </section>
  <div class="wrap relative z-10 -mt-[54px] md:-mt-[58px]"><div class="grid gap-2 md:gap-3.5" :class="['', '', 'grid-cols-2', 'grid-cols-3'][cards.length]" role="group" aria-label="选择首屏显示的游戏">
    <button v-for="card in cards" :key="card.game_id" type="button" :aria-pressed="card.game_id === chosen.game_id" class="panel focus-visible:ring-ring/50 relative isolate flex h-28 flex-col overflow-hidden rounded-[14px] px-2 py-2.5 min-[360px]:px-2.5 text-left shadow-[0_12px_32px_rgb(0_0_0/0.18)] transition-[border-color,transform] outline-none hover:-translate-y-0.5 focus-visible:ring-3 aria-pressed:border-(--line) dark:aria-pressed:bg-[color-mix(in_oklab,var(--line)_8%,var(--card))] md:h-[7.75rem] md:px-[18px] md:pt-3.5 md:pb-3" :class="'line-' + card.game_id" @click="picked = card.game_id" @mouseenter="picked = card.game_id">
      <Picture :candidates="[PORTRAITS[card.game_id]]" class="absolute top-0 right-0 -z-10 hidden h-[150%] w-40 object-cover object-top opacity-55 transition-[opacity,transform] duration-300 [mask-image:linear-gradient(90deg,transparent,#000_70%)] md:block" :class="card.game_id === chosen.game_id && 'scale-[1.04] opacity-90'" />
      <span class="flex items-center gap-1.5 text-[13.5px] font-semibold md:gap-2 md:text-[15px]"><LineBadge :game="card.game_id" size="sm" class="max-md:size-[18px] md:size-[22px]" />{{ card.display_name }}</span>
      <span class="num mt-1.5 flex items-baseline gap-[5px] text-[15px] leading-none md:mt-1"><b class="text-3xl leading-none font-[inherit] md:text-[2.5rem] md:leading-none" :class="card.stamina.state === 'old' && 'text-muted-foreground'"><TriangleAlertIcon v-if="card.expired" class="text-destructive inline size-6 md:my-1.5 md:size-7" aria-hidden="true" /><template v-else>{{ card.stamina.value ?? '—' }}</template></b><span v-if="card.stamina.maximum != null && !card.expired" class="text-muted-foreground max-md:hidden">/ {{ card.stamina.maximum }}</span></span>
      <span class="mt-auto block truncate text-[11.5px] leading-snug md:text-[13.5px]" :class="card.expired || card.stamina.state === 'full' ? 'text-now font-medium' : 'text-muted-foreground'">{{ card.expired ? '授权过期' : card.stamina.text.replace(/ 回满$/, ' 满') }}</span>
      <Meter class="mt-1 h-1 shrink-0" :value="card.expired ? null : card.stamina.value" :max="card.stamina.maximum" :game="card.game_id" :label="gameOf(card.game_id).resource" :class="card.stamina.state === 'old' && 'opacity-45'" />
    </button>
  </div></div>
</template>
