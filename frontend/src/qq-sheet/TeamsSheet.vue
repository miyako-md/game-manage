<script setup>
import { inject } from 'vue'
import DrawNotes from './DrawNotes.vue'
import FaceRow from './FaceRow.vue'
import ReportTop from './ReportTop.vue'
import { GAMES } from './games.js'
import { drawPicture } from './draw-sheet.js'
import { firstPicture, scene } from './pictures.js'
import { artOf } from './portrait.js'

const props = defineProps({ snapshot: { type: Object, required: true } }), pictures = inject('pictures')
const { game, display_data: data } = props.snapshot
// One character alone has room for the wide poster.
const picture = (row, members) => (members === 1 && artOf(game, row.art, 'poster') && firstPicture(pictures, artOf(game, row.art, 'poster'))) || drawPicture(pictures, game, row)
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section class="lead"><div v-for="(team, index) in data.rows" :key="index" class="te">
    <div class="ms" :class="`n${team.members.length}`" :style="{ gridTemplateColumns: `repeat(${team.members.length || 1},1fr)` }"><div v-for="row in team.members" :key="row.name"><img v-if="picture(row, team.members.length)" :src="picture(row, team.members.length)" :alt="row.name"><b>{{ row.name }}</b></div><div v-if="!team.members.length"><img v-if="(team.big && firstPicture(pictures, team.big)) || scene(pictures, GAMES[game].scene)" :src="(team.big && firstPicture(pictures, team.big)) || scene(pictures, GAMES[game].scene)" alt=""></div></div>
    <div class="bd"><h3>{{ team.name }}</h3><p>{{ team.text }}</p></div></div>
    <div v-if="data.small.length" class="stk"><div v-for="(team, index) in data.small" :key="index" class="pn tm"><div><b>{{ team.name }}</b><span class="s">{{ team.text }}</span></div><FaceRow v-if="team.members.length" :game="game" :people="team.members" /></div></div>
    <p v-if="data.more" class="s after">{{ data.more }}</p></section>
  <DrawNotes :notes="data.notes" />
</template>
