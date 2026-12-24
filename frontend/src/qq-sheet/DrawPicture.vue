<script setup>
import { computed, inject } from 'vue'
import { drawPicture } from './draw-sheet.js'
const props = defineProps({ game: { type: String, required: true }, row: { type: Object, required: true }, small: Boolean })
const pictures = inject('pictures'), src = computed(() => drawPicture(pictures, props.game, props.row, props.small))
</script>
<template><img v-if="src" :class="{ thing: row.item }" :src="src" :alt="row.name"><div v-else class="none"><span>{{ [...row.name][0] }}</span></div></template>
