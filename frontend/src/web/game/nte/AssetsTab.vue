<script setup>
import { useGame } from '../use-game.js'
import AssetBlock from './AssetBlock.vue'
import ExplorationBlock from './ExplorationBlock.vue'
const { capabilities } = useGame()
const has = cap => capabilities.value.includes(cap)
</script>
<template><div class="flex flex-col gap-8"><AssetBlock v-if="has('realestate')" cap="realestate" /><AssetBlock v-if="has('vehicles')" cap="vehicles" /><ExplorationBlock v-if="has('exploration')" /></div></template>
