<script setup>
import { computed, inject } from 'vue'
import { firstPicture } from './pictures.js'
/** The official picture of a house or a car, else the first letter of its name. */
const props = defineProps({ row: { type: Object, required: true } })
const pictures = inject('pictures'), src = computed(() => props.row.big ? firstPicture(pictures, props.row.big) : '')
</script>
<template><img v-if="src" :src="src" :alt="row.name"><div v-else class="none"><span>{{ [...row.name][0] }}</span></div></template>
