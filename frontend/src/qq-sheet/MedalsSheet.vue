<script setup>
import { inject } from 'vue'
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import ReportTop from './ReportTop.vue'
import { firstPicture } from './pictures.js'

const props = defineProps({ snapshot: { type: Object, required: true } }), pictures = inject('pictures')
const { game, display_data: data } = props.snapshot
const picture = row => row.icon ? firstPicture(pictures, row.icon) : ''
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section v-if="data.kinds.length" class="lead wide"><h2><GameMark :game="game" />各分类</h2><div class="pn cat"><div v-for="row in data.kinds" :key="row.name">{{ row.name }}<MeterBar :value="row.now" :max="row.max" /><span class="num">{{ row.value }}</span></div></div></section>
  <section v-if="data.rows.length"><h2><GameMark :game="game" />最近获得<small>从新到旧</small></h2><div class="md"><div v-for="(row, index) in data.rows" :key="index" :class="{ pl0: row.plated }">
    <img v-if="picture(row)" :src="picture(row)" :alt="row.name"><svg v-else viewBox="0 0 100 100"><path d="M50 3l40 23v48L50 97 10 74V26z" stroke-width="4" /><path d="M50 15l30 17v36L50 85 20 68V32z" fill="none" stroke-width="2" opacity=".6" /><text x="50" y="62" text-anchor="middle" font-size="34" font-weight="900">{{ [...row.name][0] }}</text></svg>
    <b>{{ row.name }}</b><p>{{ row.text }}<template v-if="row.plated">，<b>已镀层</b></template></p><p class="wn">{{ row.when }}</p></div></div><p v-if="data.more" class="s more">{{ data.more }}</p></section>
  <DrawNotes :notes="data.notes" />
</template>
