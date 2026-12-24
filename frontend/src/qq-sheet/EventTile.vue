<script setup>
import EventPicture from './EventPicture.vue'
import { GAMES } from './games.js'
defineProps({ event: { type: Object, required: true }, src: { type: String, default: '' }, text: { type: String, required: true }, tag: Boolean })
</script>
<template>
  <div class="tile" :class="GAMES[event.gameId].style">
    <EventPicture :src="src" :name="event.name" tile />
    <span v-if="tag" class="tag">{{ GAMES[event.gameId].name }}</span>
    <div class="tx"><b>{{ event.name }}</b><span>{{ text }}</span></div>
  </div>
</template>
