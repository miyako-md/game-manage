<script setup>
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import PartGrid from './PartGrid.vue'
import ReportTop from './ReportTop.vue'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot
const look = row => row.state === 'done' ? 'full' : /^\d/.test(row.value) ? 'num' : 'q'
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section class="lead"><h2><GameMark :game="game" />各区域</h2>
    <div v-for="(row, index) in data.rows" :key="index" class="pn nar"><header><h3>{{ row.name }}<p class="s">{{ row.text }}</p></h3><span :class="look(row)">{{ row.value.replace(/%$/, '') }}<small v-if="row.value.endsWith('%')">%</small></span></header><MeterBar :value="row.now" :max="row.max" /><PartGrid v-if="row.details.length" :rows="row.details" /><p v-if="row.more" class="s under">{{ row.more }}</p></div>
    <p v-if="data.more" class="s">{{ data.more }}</p>
  </section>
  <DrawNotes :notes="data.notes" />
</template>
