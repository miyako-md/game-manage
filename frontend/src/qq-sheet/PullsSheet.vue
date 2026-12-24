<script setup>
import DrawFigures from './DrawFigures.vue'
import DrawHero from './DrawHero.vue'
import DrawNotes from './DrawNotes.vue'
import DrawPicture from './DrawPicture.vue'
import GameMark from './GameMark.vue'
import MeterBar from './MeterBar.vue'
import { GAMES } from './games.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: data } = props.snapshot, { head } = data, { style } = GAMES[game], sure = pool => pool.state === 'exact' || pool.state === 'manual'
const large = data.rows.slice(0, 3), small = data.rows.slice(3)
</script>
<template>
  <DrawHero kind="pulls" :game="game" :art="data.art">
    <h1 v-if="head.state === 'unknown'">已垫未知</h1>
    <div v-else class="bn"><b>{{ sure(head) ? '已垫' : '至少已垫' }}</b><span class="num">{{ head.count }}</span><em>{{ sure(head) ? `/ ${head.hard} 抽` : '抽' }}</em></div>
    <MeterBar :value="sure(head) ? head.count : null" :max="head.hard" /><p>{{ head.text }}</p>
  </DrawHero>
  <section v-if="data.figures.length" class="lead"><DrawFigures :rows="data.figures" /></section>
  <section v-if="data.pools.length"><h2><GameMark :game="game" />其他卡池</h2><div class="g2"><div v-for="pool in data.pools" :key="pool.name" class="go dr">
    <p><b>{{ pool.name }}</b></p>
    <div class="gn"><span v-if="pool.state === 'unknown'" class="q">已垫未知</span><template v-else><b>{{ sure(pool) ? '已垫' : '至少已垫' }}</b><span class="num">{{ pool.count }}</span><em v-if="sure(pool) && pool.hard" class="num">/ {{ pool.hard }}</em><i v-else>抽</i></template></div>
    <MeterBar :value="sure(pool) ? pool.count : null" :max="pool.hard" /><span class="s">{{ pool.text }}</span>
  </div></div></section>
  <section v-if="data.rows.length">
    <h2><GameMark :game="game" />{{ data.word }}记录<small>从新到旧</small></h2>
    <div class="g3 rc"><div v-for="(row, index) in large" :key="index" class="tile" :class="[style, { it: row.item }]"><DrawPicture :game="game" :row="row" /><div class="tx"><b>{{ row.name }}<div class="n"><template v-if="row.count == null">抽数未知</template><template v-else>{{ row.least ? '至少' : '' }}<span class="num">{{ row.count }}</span>抽</template></div></b><span>{{ row.when }}</span></div></div></div>
    <div v-if="small.length" class="rl"><div v-for="(row, index) in small" :key="index"><DrawPicture :game="game" :row="row" small /><div><b>{{ row.name }}</b><span class="s">{{ row.text }}</span></div><MeterBar :value="row.count" :max="row.hard" /><div class="v"><template v-if="row.count == null">抽数未知</template><template v-else>{{ row.least ? '至少' : '' }}<span class="num">{{ row.count }}</span>抽</template></div></div></div>
    <p v-if="data.more" class="s under">{{ data.more }}</p>
  </section>
  <DrawNotes :notes="data.notes" />
</template>
