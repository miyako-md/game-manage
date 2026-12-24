<script setup>
import { inject } from 'vue'
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import PartGrid from './PartGrid.vue'
import ReportTop from './ReportTop.vue'
import { landPicture, percentParts } from './report-sheet.js'

const props = defineProps({ snapshot: { type: Object, required: true } }), pictures = inject('pictures')
const { game, display_data: data } = props.snapshot
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section v-if="data.near.length" class="lead"><h2><GameMark :game="game" />快探索完的</h2><div class="g2 near"><div v-for="(row, index) in data.near" :key="index" class="go dr">
    <p><b>{{ row.name }}</b><span class="s">{{ row.region }}</span></p><div class="gn"><span class="num">{{ row.value }}</span></div><MeterBar :value="row.now" :max="row.max" /><span class="s">{{ row.text }}</span>
  </div></div></section>
  <section :class="{ lead: !data.near.length }"><h2><GameMark :game="game" />各地区</h2>
    <div v-for="(row, index) in data.regions" :key="index" class="rg">
      <div class="ld"><img v-if="landPicture(pictures, row.name)" :src="landPicture(pictures, row.name)" alt=""><div><h3>{{ row.name }}<p>{{ row.text }}</p></h3><span v-if="percentParts(row.value)" class="pct">{{ percentParts(row.value)[0] }}<small>{{ percentParts(row.value)[1] }}</small></span><span v-else class="q">{{ row.value }}</span></div></div>
      <div class="bd"><MeterBar :value="row.now" :max="row.max" /><PartGrid v-if="row.open.length" :rows="row.open" /><p v-if="row.more" class="s under">{{ row.more }}</p><p v-for="fold in row.folds" :key="fold.name" class="fo"><b>{{ fold.name }}</b>{{ fold.text }}</p></div>
    </div>
    <div v-if="data.small.length" class="g2"><div v-for="(row, index) in data.small" :key="index" class="tile ww mt"><img v-if="landPicture(pictures, row.name)" class="pic" :src="landPicture(pictures, row.name)" alt=""><div class="tx"><div><b>{{ row.name }}</b><span>{{ row.text }}</span></div><em><i v-if="row.value" class="num">{{ row.value }}</i>{{ row.word }}</em></div></div></div>
  </section>
  <section v-if="data.echoes.levels.length"><h2><GameMark :game="game" />残象收录<small v-if="data.echoes.text">{{ data.echoes.text }}</small></h2><div class="pn lv4"><div v-for="row in data.echoes.levels" :key="row.name">{{ row.name }}<div class="num">{{ row.value }}</div></div></div></section>
  <DrawNotes :notes="data.notes" />
</template>
