<script setup>
import { noteLines } from './draw-sheet.js'
defineProps({ notes: { type: Array, required: true } })
</script>
<template><footer><template v-for="(line, index) in noteLines(notes)" :key="index"><br v-if="index"><template v-for="(part, place) in line" :key="place"><b v-if="part.command">{{ part.text }}</b><template v-else>{{ part.text }}</template></template></template></footer></template>
