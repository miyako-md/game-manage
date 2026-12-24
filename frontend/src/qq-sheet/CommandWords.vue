<script setup>
defineProps({ text: { type: String, required: true } })
</script>
<template><template v-for="(part, index) in text.split(/\[(.+?)\]/)" :key="index"><i v-if="index % 2">{{ part }}</i><template v-else>{{ part }}</template></template></template>
