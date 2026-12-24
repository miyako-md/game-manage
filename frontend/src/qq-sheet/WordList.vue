<script setup>
/** Words with 、 between them. A line may end after a word, never inside one. */
defineProps({ text: { type: String, required: true } })
</script>
<template><span v-for="word in text.split(/(?<=、)/)" :key="word" class="wd">{{ word }}</span></template>
