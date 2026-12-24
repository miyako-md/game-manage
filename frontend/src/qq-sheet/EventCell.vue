<script setup>
import EventPicture from './EventPicture.vue'
import { GAMES } from './games.js'
defineProps({ event: { type: Object, required: true }, src: { type: String, default: '' }, text: { type: String, required: true }, tag: Boolean })
</script>
<template>
  <div class="row sm" :class="GAMES[event.gameId].style">
    <div class="im"><EventPicture :src="src" :name="event.name" /><u v-if="tag">{{ GAMES[event.gameId].name }}</u></div>
    <div><b>{{ event.name }}</b><span>{{ text }}</span></div>
  </div>
</template>
