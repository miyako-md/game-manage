<script setup>
/** Numbered things to do. Words between backticks are a command to send. */
defineProps({ steps: { type: Array, required: true } })
</script>
<template><div class="stp"><p v-for="step in steps" :key="step"><span><template v-for="(part, index) in step.split('`')" :key="index"><b v-if="index % 2" class="ck">{{ part }}</b><template v-else>{{ part }}</template></template></span></p></div></template>
