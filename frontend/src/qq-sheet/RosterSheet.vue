<script setup>
import { computed, inject } from 'vue'
import { parseBeijingTime } from '../calendar.js'
import SlabTop from './SlabTop.vue'
import { GAMES } from './games.js'
import { firstPicture } from './pictures.js'
import { artOf } from './portrait.js'
import { readRoster } from './role-sheet.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const pictures = inject('pictures'), { game } = props.snapshot, list = readRoster(props.snapshot, parseBeijingTime(props.snapshot.as_of)), { style } = GAMES[game]
const TOP = { wuthering_waves: [['wuwa-scene-changli', 'scene-wuwa'], '50% 34%'], nte: [['scene-nte-city-5', 'scene-nte'], '50% 40%'], endfield: [['scene-endfield-duo', 'scene-endfield'], '50% 30%'] }
const large = computed(() => list.rows.slice(0, 6).map(row => ({ ...row, src: firstPicture(pictures, ...[game === 'endfield' ? '' : artOf(game, row.art, 'card'), row.big, row.icon].filter(Boolean)) })))
const small = list.rows.slice(6)
</script>
<template>
  <SlabTop :title="list.title" :text="list.text" :games="[game]" :art="[TOP[game]]" />
  <section class="next">
    <p v-if="list.empty" class="s">{{ list.empty }}</p>
    <div v-if="large.length" class="g3 rc"><div v-for="row in large" :key="row.id" class="tile" :class="[style, { four: !row.top }]"><img v-if="row.src" :src="row.src" :alt="row.name"><div v-else class="none"><span>{{ [...row.name][0] }}</span></div><div class="tx"><b>{{ row.name }}</b><span>{{ row.words.join('，') }}</span></div></div></div>
    <div v-if="small.length" class="rs"><div v-for="row in small" :key="row.id" class="rw" :class="{ four: !row.top }"><img v-if="pictures.images.has(row.icon) && !pictures.failed.has(row.icon)" :src="row.icon" :alt="row.name"><div v-else class="none"><span>{{ [...row.name][0] }}</span></div><div><b>{{ row.name }}</b><span>{{ row.words.join('，') }}</span></div></div></div>
  </section>
  <footer>{{ list.time }}。按等级从高到低排。<template v-if="small.length || large.length"><br>看一名{{ game === 'endfield' ? '干员' : '角色' }}，发 <b>{{ list.command }}</b></template></footer>
</template>
