<script setup>
import GameFace from './GameFace.vue'
import MeterBar from './MeterBar.vue'
import { GAMES } from './games.js'
defineProps({ line: { type: Object, required: true }, single: Boolean })
</script>
<template>
  <div class="pt2" :class="[GAMES[line.gameId].style, { one: single }]">
    <GameFace v-if="!single" :game="line.gameId" />
    <div class="pm"><p v-if="single"><b>{{ line.pool }}</b></p><p v-else><b>{{ GAMES[line.gameId].name }}</b>{{ line.pool }}</p><MeterBar :value="line.used" :max="line.hard" /><p class="s">{{ line.note }}</p></div>
    <div class="pl"><span v-if="line.left != null" class="num">{{ line.left }}</span>{{ line.after }}</div>
  </div>
</template>
