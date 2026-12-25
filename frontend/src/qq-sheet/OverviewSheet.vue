<script setup>
import { computed, inject } from 'vue'
import { parseBeijingTime } from '../calendar.js'
import DrawRow from './DrawRow.vue'
import GameMark from './GameMark.vue'
import HeroTop from './HeroTop.vue'
import NearEvent from './NearEvent.vue'
import PeriodTile from './PeriodTile.vue'
import SourceNotes from './SourceNotes.vue'
import StaminaCard from './StaminaCard.vue'
import { GAMES } from './games.js'
import { drawLine, headline, nearEvents, periods, readCard, readings } from './overview-sheet.js'
import { CALENDAR_HEADS, choosePictures } from './pictures.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const pictures = inject('pictures')
const now = parseBeijingTime(props.snapshot.as_of), { cards: read, missing } = props.snapshot.display_data
const cards = read.map(card => readCard(card, now)), top = headline(cards), { late, updated } = readings(cards, now)
const tiles = periods(cards, now), { shown, listed, notes } = nearEvents(props.snapshot.display_data, now), lines = cards.map(card => drawLine(card, now))
const MISSING = { none: () => '还没有授权，到网站的账号页授权', inactive: () => '授权已失效，到网站的账号页重新授权', here: name => `还没有授权，发 登录 ${name}`, here_again: name => `授权已失效，发 登录 ${name} 重新登录` }
const HERO = { wuthering_waves: '50% 40%', nte: '52% 0', endfield: '30% 42%' }
const chosen = computed(() => choosePictures(listed, pictures, CALENDAR_HEADS))
</script>
<template>
  <HeroTop :game="top.card.game_id" :now="now" :title="top.title" :text="top.text" :art="[GAMES[top.card.game_id].scene, HERO[top.card.game_id]]" />
  <section>
    <h2><GameMark />体力和待办</h2>
    <StaminaCard v-for="card in cards" :key="card.game_id" :card="card" :late="late[card.game_id]" />
    <div v-if="missing.length" class="note"><p v-for="row in missing" :key="row.game_id" :class="GAMES[row.game_id].style"><GameMark :game="row.game_id" /><b>{{ GAMES[row.game_id].name }}</b><span>{{ MISSING[row.reason](GAMES[row.game_id].name) }}</span></p></div>
  </section>
  <section v-if="tiles.length"><h2><GameMark />本期进度</h2><div class="g2"><PeriodTile v-for="period in tiles" :key="period.id" :period="period" /></div></section>
  <section>
    <h2><GameMark />近期活动</h2>
    <SourceNotes :notes="notes" />
    <div v-if="shown.length" class="lst ov"><NearEvent v-for="event in shown" :key="event.id" :event="event" :src="chosen[event.id]" /></div>
    <p v-else-if="!notes.length" class="s">没有即将开始或截止的活动</p>
  </section>
  <section><h2><GameMark />抽卡</h2><div class="pts"><DrawRow v-for="line in lines" :key="line.gameId" :line="line" /></div></section>
  <footer>{{ updated ? `数据更新于 ${updated}` : '没有可用的更新时间' }}</footer>
</template>
