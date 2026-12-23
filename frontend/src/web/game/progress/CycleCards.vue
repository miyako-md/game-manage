<script setup>
import Ring from '@/components/Ring.vue'
import { percentOf } from '../../../dashboard.js'
/** What is left of the day and the week as rings, the longer counts under them, and one line for what the source left out. See sortCards. */
defineProps({ cards: { type: Object, required: true } })
const short = value => value.toLocaleString('zh-CN')
</script>
<template>
  <div class="grid gap-3.5">
    <ul v-if="cards.main.length" class="grid gap-3.5 sm:grid-cols-2">
      <li v-for="card in cards.main" :key="card.key" class="panel flex items-center gap-4 px-4 py-4 md:px-5" :class="card.done && 'border-[color-mix(in_oklab,var(--line)_45%,var(--border))]'">
        <span v-if="card.remain != null" class="flex size-[82px] shrink-0 items-baseline justify-center rounded-full border-[1.5px] border-[color-mix(in_oklab,var(--line)_45%,transparent)] bg-[color-mix(in_oklab,var(--line)_14%,transparent)] pt-4 text-(--line-text)" :class="card.old && 'opacity-60'"><b class="num text-[2.5rem] leading-none">{{ card.remain }}</b><span class="ml-0.5 text-[13px] font-semibold">次</span></span>
        <Ring v-else :value="card.value" :max="card.total" :size="82" :stroke="6" :label="card.name" :muted="card.old"><b class="num leading-none" :class="card.value > 9999 ? 'text-xl' : 'text-[1.75rem]'" aria-hidden="true">{{ card.value }}</b></Ring>
        <div class="min-w-0"><p class="text-muted-foreground text-[12.5px]">{{ [card.period, card.note].filter(Boolean).join('，') }}</p><h3 class="text-[17px] leading-snug font-semibold [overflow-wrap:anywhere]">{{ card.name }}</h3><p class="mt-0.5 text-sm font-semibold" :class="card.old ? 'text-muted-foreground' : 'text-(--line-text)'">{{ card.status }}</p></div>
      </li>
    </ul>
    <ul v-if="cards.rest.length" class="panel grid gap-x-6 gap-y-3.5 px-4 py-4 sm:grid-cols-2 md:px-5">
      <li v-for="card in cards.rest" :key="card.key" class="flex items-center gap-3">
        <Ring :value="card.value" :max="card.total" :size="44" :stroke="4" :muted="card.old"><span class="num text-[13px]">{{ percentOf(card.value, card.total) == null ? '—' : `${Math.floor(percentOf(card.value, card.total))}%` }}</span></Ring>
        <div class="min-w-0"><h3 class="text-sm font-semibold [overflow-wrap:anywhere]">{{ card.name }}</h3><p class="text-muted-foreground text-[13px]"><b class="text-foreground font-semibold">{{ short(card.value) }}</b>{{ card.total == null ? '' : ` / ${short(card.total)}` }}<span v-if="card.note">，{{ card.note }}</span></p></div>
      </li>
    </ul>
    <p v-if="cards.missing.length" class="text-muted-foreground text-[13px]">来源没有提供：{{ cards.missing.map(card => card.name).join('、') }}。</p>
  </div>
</template>
