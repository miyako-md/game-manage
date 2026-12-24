<script setup>
import DrawFigures from './DrawFigures.vue'
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import ReportTop from './ReportTop.vue'
import StageBlock from './StageBlock.vue'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot, { war, monument, crisis } = data
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section class="lead wide"><h2><GameMark :game="game" />战争回响<small v-if="war.text">{{ war.text }}</small></h2>
    <div v-if="war.missing" class="pn bare"><b>{{ war.missing }}</b></div>
    <template v-else><div class="kx"><span><i class="y"></i>已通关</span><span><i></i>未通关</span><span><i class="u"></i>没有数据</span></div><StageBlock v-for="(row, index) in war.weeks" :key="index" :row="row" /></template>
    <div v-if="war.honors" class="pn emp"><p><b>荣誉</b><span>{{ war.honors }}</span></p></div>
  </section>
  <section><h2><GameMark :game="game" />影拓丰碑<small v-if="monument.text">{{ monument.text }}</small></h2><div v-if="monument.missing" class="pn bare"><b>{{ monument.missing }}</b></div><StageBlock v-for="(row, index) in monument.records" v-else :key="index" :row="row" /></section>
  <section><h2><GameMark :game="game" />危机合约<small v-if="crisis.text">{{ crisis.text }}</small></h2><div v-if="crisis.missing" class="pn bare"><b>{{ crisis.missing }}</b></div>
    <template v-else><DrawFigures :rows="crisis.figures" /><div v-if="crisis.rows.length" class="pn cr"><p v-for="(row, index) in crisis.rows" :key="index"><b>{{ row.name }}</b><span class="num" :class="{ slim: row.value.length > 7 }">{{ row.value }}</span><span :class="{ y: row.state === 'done' }">{{ row.text }}</span></p></div></template></section>
  <DrawNotes :notes="data.notes" />
</template>
