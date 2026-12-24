<script setup>
import DrawFigures from './DrawFigures.vue'
import DrawHero from './DrawHero.vue'
import DrawNotes from './DrawNotes.vue'
import DrawPicture from './DrawPicture.vue'
import GameMark from './GameMark.vue'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot, { odds } = data
</script>
<template>
  <DrawHero kind="plan" :game="game" :art="data.art" :topic="data.hero" />
  <section v-if="data.figures.length" class="lead wide"><h2><GameMark :game="game" />现在够抽</h2><DrawFigures :rows="data.figures" /><p class="s">{{ data.shared }}</p></section>
  <section v-if="data.targets.length">
    <h2><GameMark :game="game" />目标<small v-if="data.ranked">按优先级排</small></h2>
    <div v-for="(row, index) in data.targets" :key="index" class="tg" :class="{ it: row.item }"><DrawPicture :game="game" :row="row" /><div><h3>{{ row.name }}</h3><p class="s">{{ row.text }}</p><div class="ft"><div v-for="(cell, place) in row.figures" :key="place">{{ cell.label }}<div :class="{ k: place === 2 }"><template v-if="cell.prefix">{{ cell.prefix }} </template><span class="num" :class="{ slim: cell.prefix }">{{ cell.value }}</span>{{ cell.unit }}</div></div></div><p class="a">{{ row.advice }}</p></div></div>
    <p v-if="data.more" class="s">{{ data.more }}</p>
  </section>
  <section>
    <h2><GameMark :game="game" />{{ odds.title }}<small>{{ odds.start }}</small></h2>
    <div class="pn od" :style="{ gridTemplateColumns: `repeat(${odds.bars.length},1fr)` }"><div v-for="row in odds.bars" :key="row.pulls" :class="{ hot: row.hot }"><div class="cl"><span class="num" :class="{ slim: row.prefix }"><template v-if="row.prefix">{{ row.prefix }}<br></template>{{ row.value }}%</span><i :style="{ height: `${row.height}px` }"></i></div><p>{{ row.pulls }} 抽</p></div></div>
    <p v-if="odds.notes.length" class="s after">{{ odds.notes.join('') }}</p>
  </section>
  <DrawNotes :notes="data.notes" />
</template>
