<script setup>
import { computed } from 'vue'
import { count } from '../../../wuwa-display.js'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Meter from '@/components/Meter.vue'
import { readAt } from '@/app/format.js'
import ShareBars from './ShareBars.vue'
import { useWuwa } from './data.js'
import { explorationOf } from './overview.js'

const { snaps, now, id } = useWuwa()
const snapshot = computed(() => snaps.value.exploration), map = computed(() => explorationOf(snapshot.value?.payload))
</script>
<template>
  <DataState :snapshot="snapshot" name="探索进度" :empty="snapshot?.payload != null && map.empty ? true : undefined" :now="now">
    <div class="grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_23rem]">
      <Block title="地区探索度" :note="`读取于 ${readAt(snapshot.fetched_at, now)}`">
        <p v-if="!map.regions.length" class="text-muted-foreground border-b py-4">来源没有提供地区探索度。</p>
        <section v-for="region in map.regions" :key="region.name" class="grid gap-x-8 gap-y-2 border-b py-4 first-of-type:pt-1 md:grid-cols-[14rem_minmax(0,1fr)]" :aria-label="region.name">
          <div><p class="flex items-baseline justify-between gap-3"><span class="font-medium [overflow-wrap:anywhere]">{{ region.name }}</span><span v-if="region.progress == null" class="text-muted-foreground">未知</span><b v-else class="text-2xl font-semibold">{{ region.progress }}%</b></p><Meter class="mt-1.5" :value="region.progress" :max="100" :game="id" :label="region.name + '的探索度'" /></div>
          <ul v-if="region.areas.length" class="grid content-start gap-x-6 sm:grid-cols-2 lg:grid-cols-3"><li v-for="(area, index) in region.areas" :key="index" class="flex justify-between gap-3 py-1"><span class="text-muted-foreground [overflow-wrap:anywhere]">{{ area.name }}</span><span :class="area.progress == null ? 'text-muted-foreground' : 'font-medium'">{{ area.progress == null ? '未知' : area.progress + '%' }}</span></li></ul>
          <p v-else class="text-muted-foreground">来源没有提供各区域的进度。</p>
        </section>
      </Block>
      <Block title="残象收录">
        <template v-if="map.total != null"><p><b class="text-4xl font-semibold">{{ count(map.total) }}</b> 只已收录</p><ShareBars v-if="map.levels.length" class="mt-2" :rows="map.levels" label="各级残象的收录数" unit=" 只" shares /></template>
        <p v-else class="text-muted-foreground border-b py-4">来源没有提供残象收录数。</p>
      </Block>
    </div>
  </DataState>
</template>
