<script setup>
import { useId } from 'vue'
import { Skeleton } from '@/components/ui/skeleton'
import Picture from '@/components/Picture.vue'
import PullCards from '@/components/PullCards.vue'
/** The first screen of a draw page: the default slot is the panel on the left, `cards` the row on the right. Without cards a picture of the game stands there with `empty` as its line. */
defineProps({ game: { type: String, required: true }, title: { type: String, required: true }, note: String, cards: { type: Array, required: true }, art: { type: Array, default: () => [] }, empty: { type: String, default: '' }, busy: String })
const id = useId()
</script>
<template>
  <div v-if="busy" role="status" class="grid gap-7 lg:grid-cols-[19.75rem_minmax(0,1fr)]"><span class="sr-only">{{ busy }}</span><Skeleton class="h-[32rem]" /><Skeleton class="h-[32rem] max-lg:hidden" /></div>
  <div v-else class="grid gap-7 lg:grid-cols-[19.75rem_minmax(0,1fr)]" :class="'line-' + game">
    <slot />
    <section class="flex min-w-0 flex-col" :aria-labelledby="id">
      <header class="flex flex-wrap items-center gap-x-3 gap-y-1 pb-3.5"><h2 :id="id" class="title section-title text-xl md:text-[1.375rem]">{{ title }}</h2><p v-if="note" class="text-muted-foreground text-[13px]">{{ note }}</p></header>
      <PullCards v-if="cards.length" class="flex-1" :rows="cards" />
      <div v-else class="on-art panel cut relative isolate flex min-h-72 flex-1 items-end overflow-hidden"><Picture :candidates="art" class="absolute inset-0 -z-10 size-full object-cover object-[50%_25%]" /><p class="w-full bg-linear-to-t from-black/85 to-transparent px-5 pt-16 pb-5">{{ empty }}</p></div>
    </section>
  </div>
</template>
