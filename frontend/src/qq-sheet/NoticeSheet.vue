<script setup>
import { parseBeijingTime } from '../calendar.js'
import CodeSquare from './CodeSquare.vue'
import CommandLines from './CommandLines.vue'
import GameMark from './GameMark.vue'
import HeroTop from './HeroTop.vue'
import SlabTop from './SlabTop.vue'
import StepList from './StepList.vue'
import WordList from './WordList.vue'
import { GAMES } from './games.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { game, display_data: tip } = props.snapshot, now = parseBeijingTime(props.snapshot.as_of), ids = Object.keys(GAMES)
/** The scene of a notice about one game, by what it says. */
const SCENES = {
  expired: { wuthering_waves: ['scene-wuwa-place-3', '50% 40%'], nte: ['scene-nte-city-3', '50% 40%'], endfield: ['scene-endfield-duo', '60% 30%'] },
  refresh: { wuthering_waves: ['wuwa-scene-shorekeeper', '50% 30%'], nte: ['scene-nte-city-6', '50% 40%'], endfield: ['scene-endfield-dam', '50% 40%'] },
  role: { wuthering_waves: ['wuwa-scene-jinxi', '50% 30%'], nte: ['scene-nte', '52% 0'], endfield: ['scene-endfield', '30% 40%'] },
}
const slabs = [[['wuwa-scene-shorekeeper', 'scene-wuwa'], '50% 30%'], [['nte-card-nanally', 'scene-nte'], '50% 6%'], [[tip.portrait_url, 'scene-portrait-endfield', 'scene-endfield'], '50% 10%']]
</script>
<template>
  <HeroTop v-if="game !== 'all'" :game="game" :now="now" :title="tip.title" :text="tip.reason" :art="(SCENES[tip.look] || SCENES.role)[game]" low />
  <SlabTop v-else :title="tip.title" :text="tip.reason" :games="ids" :art="slabs" />
  <CodeSquare v-if="tip.qr?.length" :rows="tip.qr" />
  <section v-if="tip.steps.length" class="next"><StepList :steps="tip.steps" /></section>
  <section v-if="tip.rows.length" class="next"><div class="pts"><div v-for="row in tip.rows" :key="row.title" class="pt2 one" :class="GAMES[game]?.style"><div class="pm"><p><b>{{ row.title }}</b></p><p class="s"><WordList :text="row.text" /></p></div><div class="pl"><strong :class="{ full: row.warn }">{{ row.status }}</strong></div></div></div></section>
  <section v-if="tip.lines.length" class="next"><CommandLines :lines="tip.lines" /></section>
  <section v-if="tip.also.length"><h2><GameMark />不绑定也能查</h2><CommandLines :lines="tip.also" /></section>
  <footer v-if="tip.footer" class="say"><template v-for="(part, index) in tip.footer.split('`')" :key="index"><b v-if="index % 2">{{ part }}</b><template v-else>{{ part }}</template></template></footer><div v-else class="end"></div>
</template>
