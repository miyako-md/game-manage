<script setup>
import { computed } from 'vue'
import { sceneArt } from '@/app/art.js'
import Picture from '@/components/Picture.vue'
import CarGrid from './CarGrid.vue'
import CarPicture from './CarPicture.vue'
import { garageOf, isShown, topSpeed } from './assets.js'
import { ownedText } from './model.js'
/** The car on display with the fastest ones beside it, the other cars as cards, and what is missing on demand. */
const props = defineProps({ entries: { type: Array, required: true }, showId: [String, Number], showName: String })
defineEmits(['open'])
const garage = computed(() => garageOf(props.entries, props.showId))
const folded = computed(() => { const gone = garage.value.missing.filter(entry => entry.owned === false).length, unknown = garage.value.missing.length - gone; return [gone && `还没拥有的 ${gone} 辆`, unknown && `状态未知的 ${unknown} 辆`].filter(Boolean).join('，') })
</script>
<template>
  <div class="flex flex-col gap-2.5 md:gap-4">
    <div class="panel grid overflow-hidden lg:grid-cols-[1.45fr_1fr]">
      <div class="relative h-52 sm:h-72 lg:h-auto lg:min-h-80">
        <CarPicture v-if="garage.display" :entry="garage.display" class="absolute inset-0" eager><Picture :candidates="[sceneArt('nte-car')]" class="absolute inset-0 size-full object-cover" /></CarPicture>
        <Picture v-else :candidates="[sceneArt('nte-car')]" class="absolute inset-0 size-full object-cover" />
        <p v-if="!garage.display && showName" class="on-art absolute bottom-3 left-3 rounded-md bg-black/70 px-3 py-1.5 text-[13px]">正在展示 {{ showName }}</p>
      </div>
      <ul class="flex flex-col justify-center px-4 py-1.5 md:px-6 md:py-3">
        <li v-for="entry in garage.beside" :key="entry.id" class="border-b last:border-b-0">
          <button type="button" class="group/row focus-visible:ring-ring/50 flex w-full items-center justify-between gap-3 rounded-sm py-3 text-left outline-none focus-visible:ring-3 md:py-3.5" @click="$emit('open', entry)">
            <span class="min-w-0"><span class="line-clamp-2 text-[17px] leading-snug font-semibold underline-offset-4 [overflow-wrap:anywhere] group-hover/row:underline" :title="entry.name || undefined">{{ entry.name || '未命名载具' }}</span><span class="mt-0.5 block text-[13px]" :class="isShown(entry, showId) ? 'font-semibold text-(--line-text)' : 'text-muted-foreground'">{{ isShown(entry, showId) ? '展示中' : ownedText(entry.owned) }}</span></span>
            <span v-if="topSpeed(entry)" class="shrink-0 text-right" :class="isShown(entry, showId) && 'text-(--line-text)'"><span class="num block text-[2.375rem] leading-none">{{ topSpeed(entry).value }}</span><span class="text-muted-foreground block text-[13px]">极速</span></span>
          </button>
        </li>
        <li v-if="!garage.beside.length" class="text-muted-foreground py-3">还没有已拥有的载具。</li>
      </ul>
    </div>
    <CarGrid v-if="garage.rest.length" :entries="garage.rest" :show-id="showId" @open="entry => $emit('open', entry)" />
    <details v-if="garage.missing.length">
      <summary class="panel focus-visible:ring-ring/50 cursor-pointer px-4 py-3 font-medium outline-none focus-visible:ring-3">{{ folded }}</summary>
      <CarGrid class="mt-2.5 md:mt-4" :entries="garage.missing" @open="entry => $emit('open', entry)" />
    </details>
  </div>
</template>
