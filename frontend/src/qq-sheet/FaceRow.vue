<script setup>
import DrawPicture from './DrawPicture.vue'
/** The small round, slanted or square avatars of a team. Who has no picture shows the first letter, an unknown one a question mark. */
defineProps({ game: { type: String, required: true }, people: { type: Array, required: true } })
</script>
<template><div class="fc" :class="{ few: people.length < 3 }"><DrawPicture v-for="(row, index) in people" :key="index" :game="game" :row="{ ...row, name: row.name || '?' }" small /></div></template>
