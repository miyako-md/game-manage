<script setup>
import EventPicture from './EventPicture.vue'
import { GAMES } from './games.js'
defineProps({ event: { type: Object, required: true }, src: { type: String, default: '' } })
</script>
<template>
  <div class="row" :class="GAMES[event.gameId].style"><EventPicture :src="src" :name="event.name" /><div><b>{{ event.name }}</b><span><u>{{ GAMES[event.gameId].name }}</u>{{ event.category }}，{{ event.when }}</span></div><em>{{ event.left }}</em></div>
</template>
