<script setup>
import MeterBar from './MeterBar.vue'
/** Two columns of names with their numbers and bars. */
defineProps({ rows: { type: Array, required: true } })
</script>
<template><div class="ar"><div v-for="(row, index) in rows" :key="index"><p>{{ row.name }}<span class="num"><template v-if="row.value.startsWith('未知 /')"><span class="s">未知</span>{{ row.value.slice(2) }}</template><template v-else>{{ row.value }}</template></span></p><MeterBar :value="row.now" :max="row.max" /></div></div></template>
