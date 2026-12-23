<script setup>
import CarPicture from './CarPicture.vue'
import { isShown, topSpeed } from './assets.js'
import { ownedText } from './model.js'
/** Cars as cards: the picture up to the edge, the name, and the top speed. */
defineProps({ entries: { type: Array, required: true }, showId: [String, Number] })
defineEmits(['open'])
</script>
<template>
  <ul class="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:gap-4 xl:grid-cols-4 3xl:grid-cols-6">
    <li v-for="(entry, index) in entries" :key="`${entry.id}-${index}`" class="flex">
      <button type="button" class="panel group/car hover:border-(--line) focus-visible:ring-ring/50 flex w-full flex-col overflow-hidden text-left outline-none focus-visible:ring-3" @click="$emit('open', entry)">
        <CarPicture :entry="entry" :class="`aspect-[1.9] w-full shrink-0 ${entry.owned === true ? '' : 'opacity-60 grayscale'}`" />
        <span class="flex w-full flex-1 items-start justify-between gap-2 px-3 py-2.5 md:px-4 md:py-3">
          <span class="min-w-0"><span class="line-clamp-2 leading-snug font-semibold [overflow-wrap:anywhere]" :class="entry.owned !== true && 'text-muted-foreground'" :title="entry.name || undefined">{{ entry.name || '未命名载具' }}</span><span class="mt-0.5 block text-[13px]" :class="isShown(entry, showId) ? 'font-semibold text-(--line-text)' : 'text-muted-foreground'">{{ isShown(entry, showId) ? '展示中' : ownedText(entry.owned) }}</span></span>
          <span v-if="topSpeed(entry)" class="shrink-0 text-right" :class="entry.owned !== true && 'text-muted-foreground'"><span class="num block text-2xl leading-none md:text-[1.75rem]">{{ topSpeed(entry).value }}</span><span class="text-muted-foreground block text-xs">极速</span></span>
        </span>
      </button>
    </li>
  </ul>
</template>
