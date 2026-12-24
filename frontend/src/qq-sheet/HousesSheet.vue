<script setup>
import DrawNotes from './DrawNotes.vue'
import FaceRow from './FaceRow.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import PlacePicture from './PlacePicture.vue'
import ReportTop from './ReportTop.vue'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section v-if="data.rows.length" class="lead"><h2><GameMark :game="game" />已拥有</h2><div class="g2"><div v-for="(row, index) in data.rows" :key="index" class="hs" :class="{ w: !index }"><PlacePicture :row="row" /><div class="bd"><h3>{{ row.name }}</h3>
    <div class="ro"><FaceRow v-if="row.people.length" :game="game" :people="row.people" /><span v-if="row.who.length || row.also"><template v-for="(name, place) in row.who" :key="place"><u>{{ name }}</u>{{ place < row.who.length - 1 ? '、' : row.also ? '，' : '' }}</template><u>{{ row.also }}</u></span><span v-else class="s">没有人入住</span></div>
    <template v-if="row.value"><div class="fu">{{ row.label }}<span class="num">{{ row.value }}<small> / {{ row.total }}</small></span></div><MeterBar :value="row.now" :max="row.max" /></template><p class="ls">{{ row.text }}</p></div></div></div><p v-if="data.more" class="s after">{{ data.more }}</p></section>
  <section v-if="data.missing.length || data.left" class="off" :class="{ lead: !data.rows.length }"><h2><GameMark :game="game" />还没有</h2><div class="g3"><div v-for="(row, index) in data.missing" :key="index" class="tile"><PlacePicture :row="row" /><div class="tx"><b>{{ row.name }}</b></div></div><div v-if="data.left" class="tile rest3"><div class="tx"><b>另有 {{ data.left }} 处</b><span>{{ data.left_text }}</span></div></div></div></section>
  <DrawNotes :notes="data.notes" />
</template>
