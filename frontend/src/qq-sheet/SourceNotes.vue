<script setup>
import GameMark from './GameMark.vue'
import { GAMES } from './games.js'
defineProps({ notes: { type: Array, required: true } })
</script>
<template>
  <div v-if="notes.length" class="note"><p v-for="note in notes" :key="note.gameId" :class="GAMES[note.gameId].style"><GameMark :game="note.gameId" /><b>{{ GAMES[note.gameId].name }}</b><span>{{ note.text }}</span></p></div>
</template>
