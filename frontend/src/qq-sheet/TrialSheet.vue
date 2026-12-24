<script setup>
import DrawFigures from './DrawFigures.vue'
import DrawHero from './DrawHero.vue'
import DrawNotes from './DrawNotes.vue'
import GameMark from './GameMark.vue'
import { drawCells } from './draw-sheet.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot, cells = drawCells(data), LOOKS = { hit: 'u', none: 'd' }
</script>
<template>
  <DrawHero kind="trial" :game="game" :topic="data.hero" />
  <section class="lead"><DrawFigures :rows="data.figures" /></section>
  <section>
    <h2><GameMark :game="game" />每一抽</h2>
    <div class="pn gr" :class="{ b10: data.tens }"><i v-for="(cell, index) in cells" :key="index" :class="cell.look">{{ cell.number }}</i></div>
    <div class="pn ev"><p v-for="(row, index) in data.events" :key="index"><i :class="LOOKS[row.look]"></i><b>{{ row.title }}</b>{{ row.text }}<span v-if="row.note">{{ row.note }}</span></p></div>
    <p v-if="data.more" class="s under">{{ data.more }}</p>
  </section>
  <DrawNotes :notes="data.notes" />
</template>
