<script setup>
import { computed, inject } from 'vue'
import { GAMES } from './games.js'
import { firstPicture } from './pictures.js'
/** The top of a picture about all games: three slanted pictures, or one wide one. `art` is [[names…], position] each. */
const props = defineProps({ title: { type: String, required: true }, text: { type: String, default: '' }, games: { type: Array, required: true }, art: { type: Array, required: true }, plain: Boolean })
const pictures = inject('pictures')
// Left edge, width and outline, for three games and for two.
const SLABS = {
  3: [[0, 430, '0 0,100% 0,78% 100%,0 100%'], [324, 436, '24% 0,100% 0,76% 100%,0 100%'], [650, 430, '24% 0,100% 0,100% 100%,0 100%']],
  2: [[0, 594, '0 0,100% 0,82.6% 100%,0 100%'], [486, 594, '17.4% 0,100% 0,100% 100%,0 100%']],
  1: [[0, 1080, '0 0,100% 0,100% 100%,0 100%']],
}
const heads = computed(() => props.games.map((id, index) => {
  const [left, width, outline] = SLABS[props.games.length][index], [names, position] = props.art[index]
  return { id, src: firstPicture(pictures, ...names), place: { left: `${left}px`, width: `${width}px`, clipPath: `polygon(${outline})` }, position }
}))
</script>
<template>
  <div class="cal" :class="{ deep: !plain }">
    <div v-for="head in heads" :key="head.id" class="sl" :class="GAMES[head.id].style" :style="head.place"><img v-if="head.src" :src="head.src" :alt="GAMES[head.id].name" :style="head.position ? { objectPosition: head.position } : null"></div>
    <div class="tt"><h1>{{ title }}</h1><p v-if="text">{{ text }}</p></div>
  </div>
</template>
