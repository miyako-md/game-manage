<script setup>
import { computed, inject } from 'vue'
import GameFace from './GameFace.vue'
import GameMark from './GameMark.vue'
import { GAMES } from './games.js'
import { pictured } from './guide-sheet.js'
import { firstPicture } from './pictures.js'
import { guidePicture } from './portrait.js'
import { shorten } from './role-sheet.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const pictures = inject('pictures'), { game } = props.snapshot, { guide } = props.snapshot.display_data
const name = shorten(guide.command.replace('·', ' '), 24), there = src => pictures.images.has(src) && !pictures.failed.has(src)
const blocks = computed(() => guide.blocks.map(block => { const icons = pictured(guide, block).filter(row => there(row.icon)), rest = block.also.filter(word => !icons.some(row => row.name === word)); return { ...block, icons, parts: [...block.parts, ...(rest.length ? [`也可以用：${rest.join('、')}`] : [])] } }))
const picture = computed(() => guidePicture(pictures, game, guide.art, guide.image))
</script>
<template>
  <div class="hero gh" :class="[GAMES[game].style, `is-${picture.kind}`]">
    <div class="sl"><img v-if="picture.ground" class="bgs" :src="picture.ground" alt="" :style="{ objectPosition: picture.at }"><img v-if="picture.src" :src="picture.src" :alt="guide.name" class="ch" :style="picture.style"></div>
    <div><div class="who"><GameFace :game="game" />{{ GAMES[game].name }}</div><h1 :class="{ long: [...name].length > 6 }">{{ name }} 攻略<p v-if="guide.facts.length">{{ guide.facts.join('，') }}</p></h1></div>
  </div>
  <section v-if="guide.notices.length" class="next warn"><div class="note"><p v-for="text in guide.notices" :key="text"><GameMark :game="game" /><span>{{ text }}</span></p></div></section>
  <section v-for="(block, index) in blocks" :key="index">
    <h2><GameMark :game="game" />{{ block.title }}</h2>
    <div class="pn gd"><div v-if="block.icons.length" class="ics"><div v-for="row in block.icons" :key="row.name"><img :src="row.icon" :alt="row.name"><span>{{ row.name }}</span></div></div><p>{{ block.parts.join('\n\n') }}</p></div>
    <div v-if="block.key === 'teams' && guide.suggestion" class="pn gd fits"><p>{{ guide.suggestion }}</p></div>
  </section>
  <section v-if="guide.suggestion && !blocks.some(block => block.key === 'teams')"><div class="pn gd"><p>{{ guide.suggestion }}</p></div></section>
  <footer>{{ guide.credit }}<br>看自己的{{ name }}，发 <b>{{ GAMES[game].name }} {{ guide.command }}</b></footer>
</template>
