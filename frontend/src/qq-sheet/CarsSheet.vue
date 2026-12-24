<script setup>
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import PlacePicture from './PlacePicture.vue'
import ReportTop from './ReportTop.vue'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot
// The names come from the source: two letters as approved, up to six for longer ones.
const columns = row => ({ '--name': `${Math.min(6, Math.max(2, ...row.stats.map(stat => [...stat.name].length))) * 32}px` })
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section v-if="data.rows.length" class="lead"><h2><GameMark :game="game" />已拥有</h2><div class="g2"><div v-for="(row, index) in data.rows" :key="index" class="hs car" :class="{ w: !index }"><PlacePicture :row="row" /><span v-if="row.shown" class="new">展示中</span><div class="bd"><h3>{{ row.name }}
    <div class="sp0">极速<template v-if="row.value"><span class="num">{{ row.value }}</span>{{ row.unit }}</template><b v-else>未知</b></div></h3>
    <div v-if="row.stats.length" class="st5" :style="columns(row)"><div v-for="(stat, place) in row.stats" :key="place">{{ stat.name }}<MeterBar :value="stat.now" :max="stat.max" /><span class="num">{{ stat.value }}</span></div></div><p v-if="row.text" class="ls">{{ row.text }}</p></div></div></div><p v-if="data.more" class="s after">{{ data.more }}</p></section>
  <section v-if="data.missing.length || data.left" class="off cars" :class="{ lead: !data.rows.length }"><h2><GameMark :game="game" />还没有</h2><div v-if="data.missing.length" class="g3"><div v-for="(row, index) in data.missing" :key="index" class="tile"><PlacePicture :row="row" /><div class="tx"><b>{{ row.name }}</b><span>{{ row.text }}</span></div></div></div><p v-if="data.left" class="s more">{{ data.left }}</p></section>
  <DrawNotes :notes="data.notes" />
</template>
