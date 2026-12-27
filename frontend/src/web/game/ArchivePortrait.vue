<script setup>
import { computed } from 'vue'
import { archivePortrait } from '../../archive-art.js'
import Picture from '@/components/Picture.vue'

const props = defineProps({ game: String, row: Object, size: { type: Number, default: 38 } })
const portrait = computed(() => archivePortrait(props.game, props.row))
</script>
<template>
  <span aria-hidden="true" class="inline-grid shrink-0 place-items-center overflow-hidden rounded-lg bg-(--line)/10 align-middle text-sm font-semibold text-(--line-text) ring-1 ring-black/5 ring-inset"
    :style="{ width: size + 'px', height: size + 'px' }">
    <Picture :candidates="[portrait]" class="size-full object-cover" :class="{ 'origin-[50%_36%] scale-110': game === 'star_rail' }">
      {{ row.name?.slice(0, 1) || '✦' }}
    </Picture>
  </span>
</template>
