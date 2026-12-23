<script setup>
import { computed } from 'vue'
import { operatorArtwork } from '../../endfield-reports.js'
import { nteArt, wuwaArt } from '@/app/art.js'
import Meter from './Meter.vue'
import Picture from './Picture.vue'
/** The latest top-rarity pulls as pictures. The list below them has every one, so these stay out of a screen reader's way. */
const props = defineProps({ game: { type: String, required: true }, rows: { type: Array, required: true } })
const PICTURES = { wuthering_waves: name => [wuwaArt(name, 'scene'), wuwaArt(name)], nte: name => [nteArt(name)], endfield: name => [operatorArtwork({ name }, { portrait: true })] }
const cards = computed(() => props.rows.slice(0, 5).map(row => ({ ...row, pictures: [...PICTURES[props.game](row.name || ''), ...(row.pictures || [])].filter(Boolean) })))
const longest = computed(() => Math.max(1, ...cards.value.map(row => row.count || 0)))
</script>
<template>
  <ul v-if="cards.length > 1" aria-hidden="true" class="-mx-1 flex snap-x gap-2.5 overflow-x-auto px-1 pb-1 [scrollbar-width:none] md:gap-3" :class="'line-' + game">
    <li v-for="(row, index) in cards" :key="index" class="on-art group/pull relative isolate h-60 w-36 shrink-0 snap-start overflow-hidden rounded-lg bg-[linear-gradient(170deg,color-mix(in_oklab,var(--line)_30%,#1d2429),#101417)] md:h-80 md:w-auto md:min-w-0 md:max-w-64 md:flex-1">
      <Picture :candidates="row.pictures" class="absolute inset-0 -z-10 size-full object-cover object-[50%_18%] transition-transform duration-500 group-hover/pull:scale-[1.04]"><span class="absolute inset-0 -z-10 grid place-items-center pb-20 text-6xl font-bold text-white/45">{{ [...(row.name || '？')][0] }}</span></Picture>
      <div class="absolute inset-x-0 bottom-0 bg-linear-to-t from-black/92 from-35% to-transparent px-3 pt-16 pb-3 md:px-4 md:pb-4"><p class="truncate font-semibold md:text-base">{{ row.name || '未知物品' }}</p><p class="mt-0.5"><b class="mr-1 text-3xl leading-none font-semibold md:text-5xl">{{ row.count ?? '—' }}</b>{{ row.count == null ? '抽数未知' : '抽' }}</p><Meter class="mt-2 h-1" :value="row.count" :max="longest" :game="game" label="" /></div>
    </li>
  </ul>
</template>
