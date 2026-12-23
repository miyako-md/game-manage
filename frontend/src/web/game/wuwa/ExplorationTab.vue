<script setup>
import { computed } from 'vue'
import { count } from '../../../wuwa-display.js'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Meter from '@/components/Meter.vue'
import Ring from '@/components/Ring.vue'
import { readAt } from '@/app/format.js'
import ShareBars from './ShareBars.vue'
import { useWuwa } from './data.js'
import { explorationOf } from './overview.js'

const { snaps, now, id } = useWuwa()
const snapshot = computed(() => snaps.value.exploration), map = computed(() => explorationOf(snapshot.value?.payload))
</script>
<template>
  <DataState :snapshot="snapshot" name="探索进度" :empty="snapshot?.payload != null && map.empty ? true : undefined" :now="now">
    <div class="grid items-start gap-x-7 gap-y-9 xl:grid-cols-[minmax(0,1fr)_21rem]">
      <Block title="地区探索度" plain :note="`${readAt(snapshot.fetched_at, now)} 更新`">
        <p v-if="!map.regions.length" class="panel text-muted-foreground px-4 py-5">来源没有提供地区探索度。</p>
        <div v-else class="grid items-start gap-3.5 md:grid-cols-2 md:gap-[18px]">
          <section v-for="region in map.regions" :key="region.name" class="panel px-4 py-4 md:px-5" :class="region.progress >= 100 && 'border-[color-mix(in_oklab,var(--line)_45%,var(--border))]'" :aria-label="region.name">
            <div class="flex items-center gap-4"><Ring :value="region.progress" :max="100" :size="82" :stroke="6" :label="region.name + '的探索度'"><b v-if="region.progress != null" class="num text-[1.75rem] leading-none" aria-hidden="true">{{ Math.floor(region.progress) }}<small class="text-muted-foreground text-xs">%</small></b><span v-else class="text-muted-foreground text-[13px]" aria-hidden="true">未知</span></Ring><div class="min-w-0"><h3 class="title text-lg [overflow-wrap:anywhere]">{{ region.name }}</h3><p class="text-muted-foreground text-[13px]">{{ region.progress == null ? '探索度未知' : region.progress >= 100 ? '全部探索完' : `探索度 ${region.progress}%` }}</p></div></div>
            <ul v-if="region.areas.length" class="mt-4 grid gap-x-6 gap-y-3 sm:grid-cols-2"><li v-for="(area, index) in region.areas" :key="index"><p class="mb-1 flex justify-between gap-3 text-sm"><span class="[overflow-wrap:anywhere]">{{ area.name }}</span><span :class="area.progress == null ? 'text-muted-foreground' : area.progress >= 100 ? 'font-semibold text-(--line-text)' : 'font-semibold'">{{ area.progress == null ? '未知' : area.progress + '%' }}</span></p><Meter class="h-[3px]" :value="area.progress" :max="100" :game="id" :label="area.name + '的探索度'" /></li></ul>
            <p v-else class="text-muted-foreground mt-3 text-[13px]">来源没有提供各区域的进度。</p>
          </section>
        </div>
      </Block>
      <Block title="残象收录">
        <template v-if="map.total != null"><p><b class="num text-5xl leading-none">{{ count(map.total) }}</b> 只已收录</p><ShareBars v-if="map.levels.length" class="mt-3" :rows="map.levels" label="各级残象的收录数" unit=" 只" shares /></template>
        <p v-else class="text-muted-foreground">来源没有提供残象收录数。</p>
      </Block>
    </div>
  </DataState>
</template>
