<script setup>
import { computed } from 'vue'
import { faceCandidates } from '@/app/art.js'
import { gameOf } from '@/app/games.js'
import Picture from './Picture.vue'
/** The face that stands for a game. Its name is always written beside it, so this stays silent. */
const props = defineProps({ game: String, size: { type: String, default: 'md' } })
const SIZES = { sm: 'size-6 text-xs', md: 'size-7 text-[13px]', lg: 'size-10 text-lg', xl: 'size-16 text-2xl' }
const known = computed(() => gameOf(props.game))
</script>
<template>
  <span v-if="known" aria-hidden="true" class="bg-muted inline-flex shrink-0 items-center justify-center overflow-hidden font-semibold text-(--line-text)" :class="['line-' + game, SIZES[size], known.icon ? 'rounded-[25%]' : 'rounded-full']"><Picture :candidates="faceCandidates(game)" class="size-full object-cover" eager>{{ known.mark }}</Picture></span>
  <span v-else aria-hidden="true" class="border-input text-muted-foreground inline-flex shrink-0 items-center justify-center rounded-full border" :class="SIZES[size]">自</span>
</template>
