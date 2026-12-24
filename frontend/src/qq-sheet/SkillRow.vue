<script setup>
import { computed, inject } from 'vue'
/** Skill levels side by side. Icons only when every one of them has its own. */
const props = defineProps({ skills: { type: Array, required: true } })
const pictures = inject('pictures'), icons = computed(() => props.skills.every(skill => pictures.images.has(skill.icon) && !pictures.failed.has(skill.icon)))
const columns = computed(() => props.skills.length <= 5 ? props.skills.length : props.skills.length === 6 ? 3 : 4)
</script>
<template>
  <div class="pn sk" :style="{ gridTemplateColumns: `repeat(${columns},minmax(0,1fr))` }"><div v-for="(skill, index) in skills" :key="index"><img v-if="icons" :src="skill.icon" alt=""><div class="num" :class="{ w: !/^\d/.test(skill.level) }">{{ skill.level }}</div><p>{{ skill.name }}</p></div></div>
</template>
