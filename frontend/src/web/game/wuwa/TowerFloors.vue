<script setup>
import { computed, ref } from 'vue'
import { list, stamp, value } from '../../../wuwa-display.js'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import StarBar from '../progress/StarBar.vue'
import TeamList from './TeamList.vue'
import { floorStars, lacksCaps, teamOf } from './combat.js'
/** Every floor of a tower record, one zone at a time. It opens on the deep zone. */
const props = defineProps({ data: Object, names: Object })
const chosen = ref('3'), zones = computed(() => list(props.data?.difficulty_list)), zone = computed(() => zones.value.find(row => String(row.difficulty) === chosen.value))
const areaName = (area, index) => area.area_name || `区域 ${index + 1}`
</script>
<template>
  <p v-if="data?.is_unlock === false" class="text-muted-foreground">尚未解锁。</p>
  <div v-else class="flex flex-col gap-5">
    <div class="flex flex-wrap items-center justify-between gap-2"><ToggleGroup :model-value="chosen" type="single" aria-label="深塔分区" @update:model-value="next => { if (next) chosen = next }"><ToggleGroupItem v-for="row in zones" :key="row.difficulty" :value="String(row.difficulty)">{{ row.difficulty_name || `分区 ${row.difficulty}` }}</ToggleGroupItem></ToggleGroup><p v-if="data?.season_end_at" class="text-muted-foreground text-[13px]">到北京时间 {{ stamp(data.season_end_at) }}</p></div>
    <p v-if="!zone" class="text-muted-foreground border-y py-4">来源没有提供这个分区的记录。</p>
    <template v-else>
      <p v-if="lacksCaps(zone)" class="text-muted-foreground text-[13px]">来源没有提供部分楼层的星数上限，这些楼层只写已得星数。</p>
      <section v-for="(area, index) in list(zone.tower_area_list)" :key="index">
        <div class="flex items-baseline justify-between gap-3"><h4 class="text-base font-semibold">{{ areaName(area, index) }}</h4><p v-if="area.star != null || area.max_star != null"><b class="num text-xl">{{ value(area.star) }}{{ area.max_star == null ? '' : ` / ${area.max_star}` }}</b> 星</p></div>
        <StarBar v-if="area.max_star != null" class="mt-1.5" :value="area.star" :max="area.max_star" game="wuthering_waves" :label="`${areaName(area, index)}的星数`" />
        <ul v-if="list(area.floor_list).length" class="mt-2"><li v-for="(floor, number) in list(area.floor_list)" :key="number" class="grid grid-cols-[3.5rem_minmax(0,1fr)_auto] items-center gap-3 border-t py-2"><span>第 {{ value(floor.floor ?? floor.floor_index) }} 层</span><TeamList :team="teamOf(floor)" :names="names" /><span class="text-right whitespace-nowrap">{{ floorStars(floor) }}</span></li></ul>
        <p v-else class="text-muted-foreground mt-2 border-t py-2">来源没有提供分层数据。</p>
      </section>
    </template>
  </div>
</template>
