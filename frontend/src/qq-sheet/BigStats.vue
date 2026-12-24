<script setup>
import { inject } from 'vue'
/** Three large numbers and the others in two columns. */
defineProps({ big: { type: Array, required: true }, rest: { type: Array, required: true }, zeros: { type: Number, default: 0 } })
const { images } = inject('pictures')
</script>
<template>
  <div v-if="big.length" class="big2" :style="{ gridTemplateColumns: `repeat(${big.length},minmax(0,1fr))` }"><div v-for="row in big" :key="row.key" class="pn" :class="{ ic: images.has(row.icon) }"><img v-if="images.has(row.icon)" :src="row.icon" alt="">{{ row.name }}<div class="num">{{ row.value }}</div></div></div>
  <div v-if="rest.length" class="pn kv"><p v-for="(row, index) in rest" :key="index"><img v-if="images.has(row.icon)" :src="row.icon" alt="">{{ row.name }}<span class="num">{{ row.value }}</span></p></div>
  <p v-if="zeros" class="s under">另有 {{ zeros }} 项是 0，没有列出</p>
</template>
