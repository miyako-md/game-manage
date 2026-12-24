<script setup>
import { computed, inject } from 'vue'
import GameFace from './GameFace.vue'
import { GAMES } from './games.js'
import { dateLine } from './overview-sheet.js'
import { firstPicture } from './pictures.js'
/** The top of a picture about one game: its scene, the conclusion, and one line of reasons. */
const props = defineProps({ game: { type: String, required: true }, now: { type: Number, required: true }, title: { type: String, required: true }, text: { type: String, default: '' }, art: { type: Array, required: true }, low: Boolean })
const pictures = inject('pictures'), src = computed(() => firstPicture(pictures, props.art[0], GAMES[props.game].scene))
</script>
<template>
  <div class="hero" :class="[GAMES[game].style, { low }]">
    <img v-if="src" :src="src" alt="" :style="{ objectPosition: art[1] }"><span class="date">{{ dateLine(now) }}</span>
    <div><div class="who"><GameFace :game="game" />{{ GAMES[game].name }}</div><h1>{{ title }}</h1><p v-if="text">{{ text }}</p></div>
  </div>
</template>
