<script setup>
import { computed, inject } from 'vue'

const props = defineProps({ src: { type: String, default: '' }, name: { type: String, required: true }, tile: Boolean, row: Boolean })
const pictures = inject('pictures')
// A flat or tiny banner would be cut to pieces or blown up: show it whole over a blurred copy.
const whole = computed(() => { const size = pictures.sizes.get(props.src); return (props.tile || props.row) && size && (size.width / size.height > 2.7 || size.width < 320) })
</script>
<template>
  <div v-if="whole" class="fit" :class="{ pic: tile }"><img :src="src" alt=""><img :src="src" :alt="name"></div>
  <img v-else-if="src" :class="{ pic: tile }" :src="src" :alt="name">
  <div v-else class="none" :class="{ pic: tile }"><span>{{ [...name][0] }}</span></div>
</template>
