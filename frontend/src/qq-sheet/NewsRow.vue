<script setup>
import EventPicture from './EventPicture.vue'
import { GAMES } from './games.js'
defineProps({ article: { type: Object, required: true } })
</script>
<template>
  <div class="row" :class="GAMES[article.gameId].style"><div class="nf"><EventPicture :src="article.src" :name="article.name" row /></div><div><b>{{ article.name }}</b><span>{{ article.text }}</span></div></div>
</template>
