<script setup>
import { computed, inject } from 'vue'
import CommandWords from './CommandWords.vue'
import GameFace from './GameFace.vue'
import GameMark from './GameMark.vue'
import { GAMES } from './games.js'
import { firstPicture } from './pictures.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const pictures = inject('pictures'), { sections, portrait_url: portrait } = props.snapshot.display_data
const find = (...names) => computed(() => firstPicture(pictures, ...names))
const slabs = [
  { place: { left: 0, clipPath: 'polygon(0 0,100% 0,76% 100%,0 100%)' }, src: find('wuwa-scene-jinxi', 'scene-wuwa'), look: { objectPosition: '50% 30%', transform: 'scale(1.7)', transformOrigin: '46% 44%' } },
  { place: { left: '324px', clipPath: 'polygon(24% 0,100% 0,76% 100%,0 100%)' }, src: find('nte-card-zhenhong', 'scene-nte'), look: { objectPosition: '50% 0' } },
  { place: { left: '648px', width: '432px', clipPath: 'polygon(105.6px 0,100% 0,100% 100%,0 100%)' }, src: find('scene-endfield-steel', 'scene-endfield'), look: { width: '440px', objectPosition: '50% 20%' } },
]
const ART = { wuthering_waves: [find('wuwa-scene-shorekeeper', 'scene-wuwa'), '50% 30%'], nte: [find('nte-card-nanally', 'scene-nte'), '50% 6%'], endfield: [find(portrait, 'scene-portrait-endfield', 'scene-endfield'), '50% 10%'] }
/** The commands that only one game has stand on a card of that game. */
const cards = section => section.lines.every(line => line.game) ? Object.keys(GAMES).map(id => ({ id, art: ART[id], lines: section.lines.filter(line => line.game === id) })).filter(card => card.lines.length) : null
const replaceable = section => section.lines.some(line => line.syntax.startsWith('['))
</script>
<template>
  <div class="hh"><div v-for="(slab, index) in slabs" :key="index" class="sl" :style="slab.place"><img v-if="slab.src.value" :src="slab.src.value" alt="" :style="slab.look"></div><div class="tt"><h1>指令</h1><p>群里要先 @ 机器人</p></div></div>
  <section v-for="(section, index) in sections" :key="section.title" :style="index ? null : { marginTop: '52px' }">
    <h2><GameMark />{{ section.title }}</h2>
    <template v-if="cards(section)">
      <div v-for="card in cards(section)" :key="card.id" class="sp" :class="GAMES[card.id].style">
        <img v-if="card.art[0].value" class="art" :src="card.art[0].value" alt="" :style="{ objectPosition: card.art[1] }">
        <div><div class="who"><GameFace :game="card.id" />{{ GAMES[card.id].name }}</div><div class="ls"><p v-for="line in card.lines" :key="line.syntax"><b>{{ line.syntax }}</b>{{ line.text }}</p></div></div>
      </div>
    </template>
    <template v-else>
      <p v-if="replaceable(section)" class="key"><CommandWords text="[框里]" /> 的字可以换。游戏填鸣潮、异环、终末地，角色填全名。</p>
      <div class="hl"><div v-for="line in section.lines" :key="line.syntax"><b><CommandWords :text="line.syntax" /></b><span>{{ line.text }}</span></div></div>
    </template>
  </section>
  <footer>每个群要单独绑定一次。群里查到的内容，群成员都能看到。</footer>
</template>
