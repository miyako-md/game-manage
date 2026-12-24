<script setup>
import { computed, inject } from 'vue'
import GameMark from './GameMark.vue'
import { GAMES } from './games.js'
import { scene } from './pictures.js'
const props = defineProps({ game: { type: String, required: true } })
const pictures = inject('pictures'), src = computed(() => scene(pictures, `scene-face-${props.game}`))
</script>
<template><img v-if="src" class="face" :src="src" :alt="GAMES[game].name"><span v-else class="face"><GameMark :game="game" /></span></template>
