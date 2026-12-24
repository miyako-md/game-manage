<script setup>
import { computed, inject } from 'vue'
import { parseBeijingTime } from '../calendar.js'
import EventTile from './EventTile.vue'
import GameMark from './GameMark.vue'
import NewsRow from './NewsRow.vue'
import SlabTop from './SlabTop.vue'
import SourceNotes from './SourceNotes.vue'
import { GAMES } from './games.js'
import { newsNotes, readNews, updatedText } from './news-sheet.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const pictures = inject('pictures'), now = parseBeijingTime(props.snapshot.as_of), { sources, articles, limit } = props.snapshot.display_data
const single = sources.length === 1 ? sources[0].game_id : '', notes = newsNotes(sources, articles, now), hidden = sources.some(source => source.left_out)
const rows = computed(() => readNews(articles, pictures, now)), of = id => rows.value.filter(row => row.gameId === id)
const HEADS = { wuthering_waves: [['wuwa-scene-anna', 'scene-wuwa'], ''], nte: [['nte-card-baicang', 'scene-nte'], '50% 10%'], endfield: [['scene-endfield-figure', 'scene-endfield'], '50% 10%'] }
const art = single ? [[[GAMES[single].scene], '50% 30%']] : Object.keys(GAMES).map(id => HEADS[id])
const summary = !single ? `每款最近 ${limit} 条` : articles.length ? `最近 ${articles.length} 条` : '没有可以列出的公告'
</script>
<template>
  <SlabTop :title="single ? `${GAMES[single].name}公告` : '公告'" :text="summary" :games="sources.map(source => source.game_id)" :art="art" />
  <section v-if="single" class="next">
    <SourceNotes :notes="notes" />
    <div v-if="rows.length > 1" class="g2 two"><EventTile v-for="row in rows.slice(0, 2)" :key="row.id" :event="row" :src="row.src" :text="row.text" /></div>
    <div v-if="rows.length > 2 || rows.length === 1" class="lst nws"><NewsRow v-for="row in rows.length > 1 ? rows.slice(2) : rows" :key="row.id" :article="row" /></div>
  </section>
  <template v-else><section v-for="source in sources" :key="source.game_id">
    <h2><GameMark :game="source.game_id" :class="GAMES[source.game_id].style" />{{ GAMES[source.game_id].name }}</h2>
    <SourceNotes :notes="notes.filter(note => note.gameId === source.game_id)" />
    <div v-if="of(source.game_id).length" class="lst nws"><NewsRow v-for="row in of(source.game_id)" :key="row.id" :article="row" /></div>
  </section></template>
  <footer v-if="single">{{ updatedText(sources[0], now) }}{{ hidden ? '宣传片、音乐和同人投稿没有列出。' : '' }}看三款游戏的公告，发 <b>公告</b></footer>
  <footer v-else>宣传片、音乐和同人投稿没有列出。看一款游戏的更多公告，发 <b>{{ GAMES[sources[0].game_id].name }} 公告</b></footer>
</template>
