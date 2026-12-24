<script setup>
import { computed, inject } from 'vue'
import { parseBeijingTime } from '../calendar.js'
import DrawRow from './DrawRow.vue'
import EventCell from './EventCell.vue'
import GameMark from './GameMark.vue'
import HeroTop from './HeroTop.vue'
import PeriodTile from './PeriodTile.vue'
import SourceNotes from './SourceNotes.vue'
import StaminaCard from './StaminaCard.vue'
import { GAMES } from './games.js'
import { drawLine, headline, nearEvents, periods, readCard, updatedLine } from './overview-sheet.js'
import { choosePictures } from './pictures.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const pictures = inject('pictures'), { game } = props.snapshot, now = parseBeijingTime(props.snapshot.as_of)
const card = readCard(props.snapshot.display_data.cards[0], now, true), top = headline([card], true), updated = updatedLine(card, now)
const tiles = periods([card], now, true), { shown, listed, notes } = nearEvents(props.snapshot.display_data, now, true)
const lines = card.draws.map(draw => drawLine({ game_id: game, draw }, now, true))
const HERO = { wuthering_waves: ['wuwa-scene-shorekeeper', '50% 30%'], nte: ['scene-nte', '52% 0'], endfield: ['scene-endfield', '30% 40%'] }
const chosen = computed(() => choosePictures(listed, pictures))
</script>
<template>
  <HeroTop :game="game" :now="now" :title="top.title" :text="top.text" :art="HERO[game]" />
  <section><h2><GameMark :game="game" />{{ game === 'endfield' ? '理智' : '体力' }}和待办</h2><StaminaCard :card="card" single /></section>
  <section v-if="tiles.length"><h2><GameMark :game="game" />本期进度</h2><div class="g2"><PeriodTile v-for="period in tiles" :key="period.id" :period="period" single /></div></section>
  <section>
    <h2><GameMark :game="game" />最先截止的活动</h2>
    <SourceNotes :notes="notes" />
    <div v-if="shown.length" class="c2"><EventCell v-for="event in shown" :key="event.id" :event="event" :src="chosen[event.id]" :text="event.when" /></div>
    <p v-else-if="!notes.length" class="s">没有写明截止时间的活动</p>
  </section>
  <section><h2><GameMark :game="game" />抽卡</h2><div class="pts"><DrawRow v-for="(line, index) in lines" :key="index" :line="line" single /></div></section>
  <footer>{{ updated }}。全部活动发 <b>{{ GAMES[game].name }} 日历</b>，出货记录发 <b>{{ GAMES[game].name }} 抽卡</b></footer>
</template>
