<script setup>
import GameFace from './GameFace.vue'
import GameMark from './GameMark.vue'
import SlabTop from './SlabTop.vue'
import StepList from './StepList.vue'
import WordList from './WordList.vue'
import { GAMES } from './games.js'

const props = defineProps({ snapshot: { type: Object, required: true } })
const { grants, steps, reason, footer } = props.snapshot.display_data
const slabs = [[['wuwa-scene-jinxi', 'scene-wuwa'], '50% 30%'], [['nte-card-zhenhong', 'scene-nte'], '50% 0'], [['scene-endfield-duo', 'scene-endfield'], '60% 30%']]
</script>
<template>
  <SlabTop title="账号" :text="reason" :games="Object.keys(GAMES)" :art="slabs" />
  <section class="next"><div class="pts"><div v-for="(grant, index) in grants" :key="index" class="pt2 ac" :class="GAMES[grant.game_id].style">
    <GameFace :game="grant.game_id" />
    <div class="pm"><p><b>{{ GAMES[grant.game_id].name }}</b>{{ grant.source }}<u v-if="grant.is_default" class="df">默认</u></p><p v-if="grant.who" class="s">{{ grant.who }}</p><p v-if="grant.text" class="s"><WordList :text="grant.text" /></p></div>
    <div class="pl"><strong :class="{ full: grant.warn }">{{ grant.status }}</strong>{{ grant.when }}</div>
  </div></div></section>
  <section v-if="steps.length"><h2><GameMark />重新授权</h2><StepList :steps="steps" /></section>
  <footer>{{ footer }}</footer>
</template>
