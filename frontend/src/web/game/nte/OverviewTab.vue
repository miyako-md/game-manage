<script setup>
import { computed } from 'vue'
import { useGame } from '../use-game.js'
import AchievementBlock from './AchievementBlock.vue'
import ProfileBlock from './ProfileBlock.vue'
import RecordBlock from './RecordBlock.vue'
import StaminaBlock from './StaminaBlock.vue'
const { capabilities } = useGame()
const has = cap => capabilities.value.includes(cap)
const main = computed(() => has('stamina') || has('progress')), side = computed(() => has('account') || has('record'))
</script>
<template>
  <div class="grid items-start gap-8" :class="main && side && 'xl:grid-cols-[minmax(0,1fr)_23rem]'">
    <div v-if="main" class="grid min-w-0 gap-8"><StaminaBlock v-if="has('stamina')" /><AchievementBlock v-if="has('progress')" /></div>
    <div v-if="side" class="grid min-w-0 gap-8 md:max-xl:grid-cols-2"><ProfileBlock v-if="has('account')" /><RecordBlock v-if="has('record')" /></div>
  </div>
</template>
