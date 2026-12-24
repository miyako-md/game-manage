<script setup>
import GameFace from './GameFace.vue'
import MeterBar from './MeterBar.vue'
import { GAMES } from './games.js'
defineProps({ period: { type: Object, required: true }, single: Boolean })
</script>
<template>
  <div class="go" :class="GAMES[period.gameId].style">
    <p><GameFace v-if="!single" :game="period.gameId" /><b>{{ period.name }}</b></p>
    <div class="gn"><span class="num">{{ period.value ?? (period.over ? '—' : '未知') }}</span><em v-if="period.total" class="num">/ {{ period.total }}</em><i v-if="period.unit && period.value != null">{{ period.unit }}</i></div>
    <MeterBar v-if="period.total" :value="period.value" :max="period.total" />
    <span class="s">{{ period.when }}</span><span v-if="period.old" class="s">{{ period.old }}</span>
  </div>
</template>
