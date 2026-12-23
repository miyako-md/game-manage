<script setup>
import { computed } from 'vue'
import { areaViews } from '../../../nte-charts.js'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import { useGame } from '../use-game.js'
import Part from './Part.vue'
import { list, percent, show } from './model.js'
/** How far each area is explored, as one list of bars. What an area counts is read on demand. */
const { snapshots } = useGame()
const areas = computed(() => areaViews(snapshots.value.exploration?.payload?.areas))
</script>
<template>
  <Block title="探索">
    <Part cap="exploration" name="探索数据" :empty="payload => !list(payload.areas).length">
      <ul class="grid items-start gap-x-12 lg:grid-cols-2">
        <li v-for="area in areas" :key="area.key" class="min-w-0 border-b py-3 last:border-b-0 lg:nth-last-2:odd:border-b-0">
          <div class="flex items-baseline justify-between gap-3"><h3 class="font-semibold [overflow-wrap:anywhere]">{{ show(area.name) }}</h3><b class="num shrink-0 text-2xl leading-none" :class="area.known && area.pct >= 100 && 'text-(--line-text)'">{{ percent(area) }}</b></div>
          <Meter class="mt-2" game="nte" :label="String(show(area.name))" :value="area.current" :max="area.total" />
          <p class="text-muted-foreground mt-1.5 flex justify-between gap-3 text-[13px]"><span>{{ show(area.current) }} / {{ show(area.total) }}</span><span v-if="area.over" class="text-ok font-medium">已达目标</span></p>
          <details v-if="area.details.length" class="text-[13px]">
            <summary class="text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 w-fit cursor-pointer rounded-sm py-1 pr-2 font-medium outline-none focus-visible:ring-3 pointer-coarse:py-3">{{ area.details.length }} 项明细</summary>
            <dl class="grid gap-x-8 pt-1 sm:grid-cols-2"><div v-for="row in area.details" :key="row.key" class="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-1 py-1.5"><dt class="[overflow-wrap:anywhere]">{{ show(row.name) }}<span v-if="row.over" class="text-ok ml-2 font-medium">已达目标</span></dt><dd class="font-medium">{{ show(row.current) }}<span class="text-muted-foreground font-normal"> / {{ show(row.total) }}</span></dd><dd class="col-span-2"><Meter class="h-1" game="nte" :label="String(show(row.name))" :value="row.current" :max="row.total" /></dd></div></dl>
          </details>
        </li>
      </ul>
    </Part>
  </Block>
</template>
