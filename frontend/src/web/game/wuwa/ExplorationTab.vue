<script setup>
import { computed, ref } from 'vue'
import { count } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import RegionCard from './RegionCard.vue'
import { useWuwa } from './data.js'
import { areaCount, echoLevels, explorationView } from './exploration.js'
import { explorationOf } from './overview.js'

const { snaps, now, id } = useWuwa()
const snapshot = computed(() => snaps.value.exploration), map = computed(() => explorationOf(snapshot.value?.payload)), view = computed(() => explorationView(map.value)), echoes = computed(() => echoLevels(map.value))
const FEW = 6, every = ref(false), near = computed(() => every.value ? view.value.near : view.value.near.slice(0, FEW))
const columns = computed(() => Math.min(view.value.open.length, 5)), across = computed(() => Math.min(6, Math.max(4, view.value.near.length)))
</script>
<template>
  <DataState :snapshot="snapshot" name="探索进度" :empty="snapshot?.payload != null && map.empty ? true : undefined" :now="now">
    <div class="flex flex-col gap-9">
      <Block v-if="view.near.length" title="差一点就满" plain note="85% 以上的区域">
        <template v-if="view.near.length > FEW" #actions><Button size="sm" variant="ghost" class="-my-1.5" :aria-expanded="every" @click="every = !every">{{ every ? '只看前几个' : `全部 ${view.near.length} 个` }}</Button></template>
        <ul class="near grid gap-2.5 md:gap-3.5" :style="{ '--across': across }"><li v-for="(area, index) in near" :key="index" class="panel flex gap-x-3 gap-y-2 px-4 py-3 max-sm:flex-col max-sm:justify-between max-sm:px-3.5 sm:items-center sm:justify-between"><span class="min-w-0"><span class="block font-semibold [overflow-wrap:anywhere]">{{ area.name }}</span><span class="text-muted-foreground block text-[13px]">{{ area.region }}</span></span><span class="shrink-0 max-sm:flex max-sm:flex-wrap max-sm:items-baseline max-sm:gap-x-2 sm:text-right"><b class="num block text-[1.75rem] leading-none text-(--line-text)">{{ area.progress }}<small class="text-sm">%</small></b><span class="text-muted-foreground text-[13px]">还差 {{ area.left }}%</span></span></li></ul>
      </Block>
      <Block title="地区探索度" plain :note="`${readAt(snapshot.fetched_at, now)} 更新`">
        <p v-if="!map.regions.length" class="panel text-muted-foreground px-4 py-5">来源没有提供地区探索度。</p>
        <div v-else class="lands grid gap-3.5 md:gap-[18px]" :style="{ '--columns': columns }"><RegionCard v-for="(region, index) in view.open" :key="index" :region="region" :game="id" /></div>
        <ul v-if="view.rest.length" class="mt-3.5 grid gap-3.5 md:mt-[18px] md:grid-cols-2 md:gap-[18px]" aria-label="其他地区">
          <li v-for="(region, index) in view.rest" :key="index" class="slim on-art border relative isolate flex min-h-20 items-center justify-between gap-4 overflow-hidden px-4 py-3 last:odd:col-span-full md:px-5"><Picture :candidates="[region.picture, heroArt(id)].filter(Boolean)" class="absolute inset-0 -z-10 size-full object-cover" /><span class="min-w-0"><b class="title block text-lg">{{ region.name }}</b><span class="block text-[13px] text-white/85">{{ areaCount(region) }}</span></span><b v-if="region.finished" class="num shrink-0 text-3xl text-(--line-text)">100<small class="text-base">%</small></b><span v-else class="shrink-0 text-white/85">探索度未知</span></li>
        </ul>
      </Block>
      <Block title="残象收录">
        <p v-if="map.total == null" class="text-muted-foreground py-2">来源没有提供残象收录数。</p>
        <div v-else class="grid gap-x-12 gap-y-5 py-1 md:grid-cols-[auto_minmax(0,1fr)] md:items-center">
          <p><b class="num text-6xl leading-none">{{ count(map.total) }}</b> 只已收录</p>
          <div v-if="echoes.rows.length">
            <div class="flex h-4 gap-[3px] overflow-hidden rounded-[4px]" aria-hidden="true"><i v-for="row in echoes.rows.filter(row => row.share)" :key="row.label" class="min-w-1" :style="{ flexGrow: row.share, flexBasis: 0, background: `color-mix(in oklab, var(--line) ${row.strength}%, var(--card))` }" /></div>
            <dl class="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-4"><div v-for="row in echoes.rows" :key="row.label"><dt class="text-muted-foreground flex items-center gap-2 text-[13.5px]"><i class="size-2.5 shrink-0 rounded-[2px]" :style="{ background: `color-mix(in oklab, var(--line) ${row.strength}%, var(--card))` }" aria-hidden="true" />{{ row.label }}</dt><dd class="mt-0.5"><span v-if="row.value == null" class="text-muted-foreground">未知</span><template v-else><b class="num text-3xl leading-tight">{{ count(row.value) }}</b> 只</template></dd></div></dl>
            <p v-if="echoes.unlisted" class="text-muted-foreground mt-3 text-[13px]">另有 {{ count(echoes.unlisted) }} 只没有写明级别。</p>
          </div>
        </div>
      </Block>
    </div>
  </DataState>
</template>
<style scoped>
.slim { background: rgb(var(--shade)); border-radius: var(--radius); }
.slim::before { content: ""; position: absolute; inset: 0; z-index: -5; background: linear-gradient(90deg, rgb(var(--shade) / 0.9), rgb(var(--shade) / 0.62)); }
.near { grid-template-columns: repeat(2, minmax(0, 1fr)); }
@media (min-width: 64rem) {
  .near { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .lands { grid-template-columns: repeat(min(2, var(--columns)), minmax(0, 1fr)); }
  /* An odd last region takes the whole row instead of leaving a hole. */
  .lands > :last-child:nth-child(odd) { grid-column: 1 / -1; }
}
@media (min-width: 108rem) {
  .near { grid-template-columns: repeat(var(--across), minmax(0, 1fr)); }
  .lands { grid-template-columns: repeat(var(--columns), minmax(0, 1fr)); }
  .lands > :last-child:nth-child(odd) { grid-column: auto; }
}
</style>
