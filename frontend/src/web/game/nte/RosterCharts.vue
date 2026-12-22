<script setup>
import { computed } from 'vue'
import { rosterStats } from './model.js'
/** How the roster divides by quality, element and level. Characters without the value are left out and counted below. */
const props = defineProps({ roles: { type: Array, required: true } })
const stats = computed(() => rosterStats(props.roles))
const missing = computed(() => stats.value.charts.map(([name, rows]) => [name, props.roles.length - rows.reduce((sum, row) => sum + row.value, 0)]).filter(([, count]) => count > 0))
const width = (value, rows) => value / Math.max(...rows.map(row => row.value)) * 100 + '%'
</script>
<template>
  <div>
    <div class="grid gap-x-10 gap-y-4 md:grid-cols-3">
      <table v-for="[name, rows] in stats.charts" :key="name" class="h-fit w-full"><caption class="text-muted-foreground pb-1 text-left text-[13px]">按{{ name }}</caption><thead class="sr-only"><tr><th scope="col">{{ name }}</th><th scope="col">人数</th></tr></thead>
        <tbody><tr v-for="row in rows" :key="row.label"><th scope="row" class="w-14 py-0.5 text-left font-normal">{{ row.label }}{{ name === '品质' ? ' 级' : '' }}</th><td class="py-0.5"><span class="flex items-center gap-2"><i v-if="row.value" class="h-3 rounded-r-[3px] bg-(--line)" :style="{ width: `calc((100% - 2rem) * ${parseFloat(width(row.value, rows)) / 100})` }" aria-hidden="true" />{{ row.value }}</span></td></tr></tbody></table>
    </div>
    <p v-if="stats.averageLevel != null || missing.length" class="text-muted-foreground mt-2 text-[13px]">{{ [stats.averageLevel != null && `平均 ${stats.averageLevel} 级，最高 ${stats.maxLevel} 级`, missing.length && `没有提供的不计入：${missing.map(([name, count]) => `${name} ${count} 名`).join('、')}`].filter(Boolean).join('。') }}。</p>
  </div>
</template>
