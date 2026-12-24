<script setup>
import DrawFigures from './DrawFigures.vue'
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import ReportTop from './ReportTop.vue'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section class="lead"><DrawFigures :rows="data.figures" /></section>
  <section v-if="data.rows.length"><h2><GameMark :game="game" />各分类</h2><div class="rl a"><div v-for="(row, index) in data.rows" :key="index"><b>{{ row.name }}</b><MeterBar :value="row.now" :max="row.max" /><div class="v"><template v-if="row.value === '未知'">未知 </template><span v-else class="num">{{ row.value }}</span><em class="num">{{ ` ${row.total}` }}</em></div></div></div><p v-if="data.more" class="s under">{{ data.more }}</p></section>
  <DrawNotes :notes="data.notes" />
</template>
