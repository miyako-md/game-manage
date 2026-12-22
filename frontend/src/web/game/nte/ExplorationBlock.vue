<script setup>
import { computed } from 'vue'
import { areaViews } from '../../../nte-charts.js'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { list, percent, show } from './model.js'
const { snapshots } = useGame()
const areas = computed(() => areaViews(snapshots.value.exploration?.payload?.areas))
</script>
<template>
  <Block title="探索">
    <Part cap="exploration" name="探索数据" :empty="payload => !list(payload.areas).length">
      <ul class="grid gap-x-10 gap-y-6 md:grid-cols-2 xl:grid-cols-3"><li v-for="area in areas" :key="area.key">
        <div class="flex items-baseline justify-between gap-3"><h3 class="font-semibold [overflow-wrap:anywhere]">{{ show(area.name) }}</h3><span class="shrink-0"><b class="text-xl font-semibold">{{ percent(area) }}</b></span></div>
        <Meter class="mt-1.5" game="nte" :label="String(show(area.name))" :value="area.current" :max="area.total" />
        <p class="text-muted-foreground mt-1.5 flex justify-between text-[13px]"><span>{{ show(area.current) }} / {{ show(area.total) }}</span><span v-if="area.over" class="text-ok font-medium">已达目标</span></p>
        <table v-if="area.details.length" class="mt-2 w-full"><caption class="sr-only">{{ show(area.name) }}的明细</caption><tbody><tr v-for="row in area.details" :key="row.key" class="border-b first:border-t"><th scope="row" class="w-20 py-1.5 pr-3 text-left font-normal [overflow-wrap:anywhere]">{{ show(row.name) }}</th><td class="py-1.5"><Meter game="nte" :label="String(show(row.name))" :value="row.current" :max="row.total" /></td><td class="w-24 py-1.5 pl-3 text-right whitespace-nowrap">{{ show(row.current) }}<span class="text-muted-foreground"> / {{ show(row.total) }}</span><span v-if="row.over" class="text-ok block text-xs font-medium">已达目标</span></td></tr></tbody></table>
      </li></ul>
    </Part>
  </Block>
</template>
