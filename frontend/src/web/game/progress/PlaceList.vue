<script setup>
import Meter from '@/components/Meter.vue'
/** Regions with how far each is explored or built: [{ key, name, note, percent, least }]. `least` writes ≥ before a share that leaves something out. */
defineProps({ rows: { type: Array, required: true }, game: String, what: { type: String, required: true } })
</script>
<template>
  <ul class="panel px-4 pt-2 pb-3 md:px-5">
    <li v-for="row in rows" :key="row.key" class="grid grid-cols-[minmax(0,1fr)_auto] items-baseline gap-x-3 gap-y-1 border-t py-[11px] first:border-t-0">
      <span class="font-semibold [overflow-wrap:anywhere]">{{ row.name }}<span v-if="row.note" class="text-muted-foreground ml-2 text-[13px] font-normal">{{ row.note }}</span></span>
      <span v-if="row.percent == null" class="text-muted-foreground text-[13.5px]">未知</span>
      <b v-else class="num text-2xl leading-tight" :class="row.percent >= 100 && 'text-(--line-text)'">{{ row.least ? '≥' : '' }}{{ row.percent }}<small class="text-muted-foreground ml-px text-sm">%</small></b>
      <Meter class="col-span-2" :class="row.percent == null && 'opacity-45'" :value="row.percent" :max="100" :game="game" :label="`${row.name}的${what}`" />
    </li>
  </ul>
</template>
