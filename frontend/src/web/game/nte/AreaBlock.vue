<script setup>
import { computed } from 'vue'
import { areaViews } from '../../../nte-charts.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import { gameAddress } from '@/app/router.js'
import PlaceList from '../progress/PlaceList.vue'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { list, show } from './model.js'
/** How far each part of the city is explored; the details are under 收藏. */
const { snapshots } = useGame()
const rows = computed(() => areaViews(snapshots.value.exploration?.payload?.areas).map(area => ({ key: area.key, name: show(area.name), note: `${show(area.current)} / ${show(area.total)}`, percent: area.known ? Math.floor(area.pct) : null })))
</script>
<template>
  <Block title="探索度" plain><template #actions><Button as="a" size="sm" variant="ghost" class="-my-1.5" :href="gameAddress('nte', 'assets')">各区明细</Button></template><Part cap="exploration" name="探索数据" :empty="payload => !list(payload.areas).length"><PlaceList :rows="rows" game="nte" what="探索度" /></Part></Block>
</template>
