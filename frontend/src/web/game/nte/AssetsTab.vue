<script setup>
import { useGame } from '../use-game.js'
import AreaList from './AreaList.vue'
import AssetBlock from './AssetBlock.vue'
const { capabilities } = useGame()
const has = cap => capabilities.value.includes(cap)
</script>
<template><div class="flex flex-col gap-10"><AssetBlock v-if="has('realestate')" cap="realestate" /><AssetBlock v-if="has('vehicles')" cap="vehicles" /><AreaList v-if="has('exploration')" /></div></template>
