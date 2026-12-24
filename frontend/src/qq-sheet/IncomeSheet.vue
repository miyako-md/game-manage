<script setup>
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import ReportTop from './ReportTop.vue'
import SourceRows from './SourceRows.vue'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot
</script>
<template>
  <ReportTop :snapshot="snapshot" />
  <section class="lead"><h2><GameMark :game="game" />星声来源</h2><SourceRows :sources="data.star" /></section>
  <section><h2><GameMark :game="game" />贝币</h2><div class="tot"><span v-if="data.coin.value" class="num">{{ data.coin.value }}</span><b v-else>总数未知</b><span>{{ data.coin.text }}</span></div><SourceRows :sources="data.coin" /></section>
  <DrawNotes :notes="data.notes" />
</template>
