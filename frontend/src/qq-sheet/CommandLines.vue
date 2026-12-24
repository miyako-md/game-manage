<script setup>
defineProps({ lines: { type: Array, required: true } })
</script>
<template><div class="hl open"><div v-for="line in lines" :key="line.syntax"><b>{{ line.syntax }}</b><span v-if="line.text">{{ line.text }}</span></div></div></template>
