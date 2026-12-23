<script setup>
import RunningEvents from '../progress/RunningEvents.vue'
import { useGame } from '../use-game.js'
import AchievementBlock from './AchievementBlock.vue'
import AreaBlock from './AreaBlock.vue'
import ProfileBlock from './ProfileBlock.vue'
import RecordBlock from './RecordBlock.vue'
import StaminaBlock from './StaminaBlock.vue'
const { capabilities } = useGame()
const has = cap => capabilities.value.includes(cap)
</script>
<template>
  <div class="flex flex-col gap-9">
    <div v-if="has('stamina') || has('exploration')" class="grid items-start gap-x-7 gap-y-9 lg:grid-cols-2"><StaminaBlock v-if="has('stamina')" /><AreaBlock v-if="has('exploration')" /></div>
    <RunningEvents />
    <AchievementBlock v-if="has('progress')" />
    <div v-if="has('account') || has('record')" class="grid items-start gap-x-7 gap-y-9 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]"><ProfileBlock v-if="has('account')" /><RecordBlock v-if="has('record')" /></div>
  </div>
</template>
