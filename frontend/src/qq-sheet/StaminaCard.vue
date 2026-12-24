<script setup>
import { computed, inject } from 'vue'
import GameFace from './GameFace.vue'
import MeterBar from './MeterBar.vue'
import { GAMES } from './games.js'
import { firstPicture } from './pictures.js'
const props = defineProps({ card: { type: Object, required: true }, late: { type: String, default: '' }, single: Boolean })
const pictures = inject('pictures')
const ART = { wuthering_waves: [['wuwa-card-jinxi', 'scene-wuwa'], '50% 0'], nte: [['nte-card-zaowu', 'scene-nte'], '50% 6%'], endfield: [['scene-portrait-endfield', 'scene-endfield'], '50% 10%'] }
const [names, position] = ART[props.card.game_id]
const art = computed(() => firstPicture(pictures, props.card.portrait_url, ...names))
const known = computed(() => props.card.stamina.value != null)
const dim = computed(() => props.card.expired || props.card.stamina.state === 'old')
</script>
<template>
  <div class="gc" :class="GAMES[card.game_id].style">
    <img v-if="art" class="art" :src="art" alt="" :style="{ objectPosition: position }">
    <div>
      <div v-if="!single" class="who"><GameFace :game="card.game_id" /><b>{{ GAMES[card.game_id].name }}</b><span v-if="card.who">{{ card.who }}</span></div>
      <div v-else-if="card.who" class="who own">{{ card.who }}</div>
      <div class="st"><template v-if="known"><div class="num" :class="{ dim }">{{ card.stamina.value }}</div><em class="num">/ {{ card.stamina.maximum ?? '未知' }}</em></template><div v-else class="num word">未知</div><span :class="{ full: card.line.warn, below: dim }">{{ card.line.text }}</span></div>
      <MeterBar :value="card.stamina.value" :max="card.stamina.maximum" />
      <div v-if="card.todos.length" class="todo"><div v-for="todo in card.todos" :key="todo.name" :class="{ ok: todo.done || todo.pending }">{{ todo.name }}<b>{{ todo.value }}</b></div></div>
      <p v-if="late" class="s late">{{ late }}</p>
    </div>
  </div>
</template>
