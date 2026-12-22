<script setup>
import { computed } from 'vue'
import { sectionsFor } from '../../../search-index.js'
import NewsTab from '../NewsTab.vue'
import { useGame } from '../use-game.js'
import AssetsTab from './AssetsTab.vue'
import CharactersTab from './CharactersTab.vue'
import GachaTab from './GachaTab.vue'
import OverviewTab from './OverviewTab.vue'
import TeamsTab from './TeamsTab.vue'
/** Every tab this account has, on one page and in the order of the tabs. */
const TABS = { overview: OverviewTab, characters: CharactersTab, gacha: GachaTab, assets: AssetsTab, teams: TeamsTab, news: NewsTab }
const { allCapabilities } = useGame()
const sections = computed(() => sectionsFor({ game_id: 'nte', capabilities: allCapabilities.value }).filter(([id]) => TABS[id]))
</script>
<template><div class="flex flex-col gap-10"><section v-for="[id, label] in sections" :key="id" :aria-label="label"><component :is="TABS[id]" /></section></div></template>
