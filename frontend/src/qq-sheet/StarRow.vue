<script setup>
defineProps({ stars: { type: Number, required: true }, cap: { type: Number, required: true } })
</script>
<template><span class="str"><svg v-for="index in cap" :key="index" viewBox="0 0 24 24" :class="{ o: index > stars }"><path d="M12 1.8l3.1 6.6 7.2.9-5.3 5 1.4 7.1-6.4-3.5-6.4 3.5L7 14.3l-5.3-5 7.2-.9z" /></svg></span></template>
