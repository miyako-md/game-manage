<script setup>
import { computed } from 'vue'
import { signInArt, visitorArt } from '@/app/art.js'
import { GAMES } from '@/app/games.js'
import Picture from '@/components/Picture.vue'

/** The pictures of a page before signing in: the three games side by side, or one of them alone. */
const props = defineProps({ only: String })
const games = computed(() => props.only ? GAMES.filter(game => game.game_id === props.only) : GAMES)
// The part of each wide picture that its narrow column shows, and the part that shows when it stands alone.
const POSITIONS = { wuthering_waves: 'object-[64%_40%]', nte: 'object-[50%_20%]', endfield: 'object-[26%_20%]' }
const ALONE = { wuthering_waves: 'object-[50%_15%]', nte: 'object-[88%_16%]' }
</script>
<template>
  <div class="relative grid h-44 overflow-hidden bg-[#0b0e12] lg:h-auto" :class="!only && 'grid-cols-3'" aria-hidden="true">
    <div v-for="game in games" :key="game.game_id" class="relative overflow-hidden border-b-4 border-(--line)" :class="'line-' + game.game_id"><Picture :candidates="[only && visitorArt[game.game_id], signInArt[game.game_id]]" class="absolute inset-0 size-full object-cover" :class="(only ? ALONE : POSITIONS)[game.game_id]" eager /></div>
    <div class="absolute inset-0 bg-linear-to-t from-[#0b0e12]/70 to-transparent to-50%" />
  </div>
</template>
