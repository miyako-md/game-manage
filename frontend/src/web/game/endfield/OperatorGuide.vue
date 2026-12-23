<script setup>
import { computed } from 'vue'
import GuideArticle from './GuideArticle.vue'
import { guideOf } from './guides.js'
/** The guide of one operator, if there is one. */
const props = defineProps({ name: { type: String, required: true }, operators: Array })
const guide = computed(() => guideOf(props.name))
</script>
<template><GuideArticle v-if="guide" in-sheet :guide="guide" :operators="operators" /><p v-else class="text-muted-foreground">还没有收录{{ name }}的攻略。</p></template>
