<script setup>
import { gameOf } from '@/app/games.js'
defineProps({ game: String, size: { type: String, default: 'md' } })
</script>
<template>
  <span v-if="gameOf(game)" aria-hidden="true" class="inline-flex shrink-0 items-center justify-center bg-(--badge) font-semibold text-(--badge-fg)"
    :class="['line-' + game, size === 'lg' ? 'size-9 rounded-md text-lg' : 'size-6 rounded-sm text-[13px]']">{{ gameOf(game).mark }}</span>
  <span v-else aria-hidden="true" class="border-input text-muted-foreground inline-flex size-6 shrink-0 items-center justify-center rounded-sm border text-[13px]">自</span>
</template>
