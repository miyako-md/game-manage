<script setup>
import { computed, inject } from 'vue'
import GameFace from './GameFace.vue'
import { GAMES } from './games.js'
import { drawHero } from './draw-sheet.js'
/** The top of a picture about draws. `topic` holds a sentence with one large number, or a title. */
const props = defineProps({ kind: { type: String, required: true }, game: { type: String, required: true }, art: { type: String, default: '' }, topic: { type: Object, default: null } })
const pictures = inject('pictures'), picture = computed(() => drawHero(pictures, props.kind, props.game, props.art))
</script>
<template>
  <div class="hero ph" :class="GAMES[game].style">
    <div class="sl" :class="{ lowtop: picture.low }"><img v-if="picture.src" class="bg" :src="picture.src" alt="" :style="{ objectPosition: picture.at, filter: picture.light ? `brightness(${picture.light})` : null }"><img v-if="picture.figure" class="fig" :src="picture.figure" :alt="art" :style="picture.style"></div>
    <div>
      <div class="who"><GameFace :game="game" />{{ GAMES[game].name }}</div>
      <div v-if="topic" class="say"><h1 v-if="topic.title">{{ topic.title }}</h1><div v-else class="bn"><b>{{ topic.label }}<template v-if="topic.prefix">{{ topic.prefix }}</template></b><span class="num">{{ topic.value }}</span><em>{{ topic.unit }}</em></div>{{ topic.text }}</div>
      <slot />
    </div>
  </div>
</template>
