<script setup>
import { computed } from 'vue'
const props = defineProps({ value: { type: Number, default: null }, max: { type: Number, default: null } })
const known = computed(() => props.value != null && props.max > 0)
</script>
<template><div class="bar" :class="{ un: !known }"><i v-if="known" :style="{ width: `${Math.min(100, Math.max(0, value / max * 100))}%` }"></i></div></template>
