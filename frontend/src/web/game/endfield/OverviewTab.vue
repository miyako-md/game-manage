<script setup>
import { computed } from 'vue'
import { ChevronRightIcon } from '@lucide/vue'
import { rarityParts } from '../../../endfield-reports.js'
import { readAt } from '@/app/format.js'
import { gameAddress } from '@/app/router.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import CycleCards from '../progress/CycleCards.vue'
import Numbers from '../progress/Numbers.vue'
import PlaceList from '../progress/PlaceList.vue'
import RunningEvents from '../progress/RunningEvents.vue'
import Artwork from './Artwork.vue'
import AttendanceBlock from './AttendanceBlock.vue'
import DrawDigest from './DrawDigest.vue'
import LatestNews from './LatestNews.vue'
import MissingSource from './MissingSource.vue'
import SourceNote from './SourceNote.vue'
import { dayCards, nameOf, regionShare, rows, shown } from './profile.js'
import { useSources } from './sources.js'

const { skland, hypergryph, profile, report, outdated, now } = useSources()
const overview = computed(() => report.value.overview || {}), base = computed(() => overview.value.base || {})
const cards = computed(() => dayCards(overview.value.progress, { snapshot: profile.value, outdated: outdated.value, expired: ['expired', 'auth_expired'].includes(skland.value?.account.state) || profile.value?.poll_status?.state === 'auth_expired', now: now.value }))
const regions = computed(() => rows(report.value.regions?.items).map((region, index) => ({ key: region.id || index, name: nameOf(region), note: `等级 ${shown(region.level)}`, ...regionShare(region) })))
const training = computed(() => report.value.training?.summary || {})
const counts = computed(() => [
  { tab: 'operators', label: '已记录干员', value: training.value.listed_count, note: rarityParts(training.value.rarity_counts).map(part => `${part.label} ${part.value}`).join('，') },
  { tab: 'regions', label: '建设地区', value: report.value.regions?.summary?.region_count },
  { tab: 'ship', label: '帝江号房间', value: report.value.ship?.summary?.room_count },
])
const mission = computed(() => typeof base.value.main_mission === 'string' ? base.value.main_mission.trim() : '')
</script>
<template>
  <div class="flex flex-col gap-9">
    <SourceNote :uses="['skland', 'hypergryph']" />
    <MissingSource v-if="!skland" need="skland" shows="理智、每日和每周进度、签到，以及干员、地区建设、帝江号、光荣之路、挑战记录和蓝图收藏" />
    <DataState v-else :snapshot="profile" name="森空岛档案" :now="now">
      <div class="grid items-start gap-x-7 gap-y-9 lg:grid-cols-2">
        <Block title="日常和周常" plain><CycleCards v-if="rows(overview.progress).length" :cards="cards" /><p v-else class="panel text-muted-foreground px-4 py-5">来源没有提供进度。</p></Block>
        <Block title="地区建设" plain note="已收集的比例"><template #actions><Button as="a" size="sm" variant="ghost" class="-my-1.5" :href="gameAddress('endfield', 'regions')">各地区明细</Button></template><PlaceList v-if="regions.length" :rows="regions" game="endfield" what="收集进度" /><p v-else class="panel text-muted-foreground px-4 py-5">还没有地区建设资料。</p></Block>
      </div>
    </DataState>
    <RunningEvents />
    <div class="grid items-start gap-x-7 gap-y-9 xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
      <div class="flex min-w-0 flex-col gap-9">
        <Block v-if="skland && profile?.payload" title="档案" :note="base.role_id ? `UID ${base.role_id}` : ''">
          <div class="flex flex-wrap items-center gap-x-10 gap-y-4"><div class="flex min-w-0 items-center gap-3"><Artwork :src="base.avatar_url" :name="base.name || '管理员'" class="size-14 text-lg" /><div class="min-w-0"><p class="text-lg font-semibold [overflow-wrap:anywhere]">{{ base.name || '昵称未知' }}</p><p class="text-muted-foreground text-[13px]">主线 {{ mission || '未提供' }}</p></div></div><Numbers :rows="[['账号等级', base.level], ['探索等级', base.world_level]]" /></div>
          <ul class="mt-4 grid grid-cols-3 divide-x border-y"><li v-for="row in counts" :key="row.tab"><a :href="gameAddress('endfield', row.tab)" class="hover:bg-muted/60 focus-visible:ring-ring/50 block h-full px-3 py-2.5 outline-none focus-visible:ring-3 md:px-4"><span class="text-muted-foreground flex items-center justify-between gap-1 text-[13px]">{{ row.label }}<ChevronRightIcon class="size-3.5 shrink-0" aria-hidden="true" /></span><b class="num block text-2xl leading-8" :class="row.value == null && 'text-muted-foreground text-base'">{{ shown(row.value) }}</b><span v-if="row.note" class="text-muted-foreground block text-xs max-sm:hidden">{{ row.note }}</span></a></li></ul>
          <p class="text-muted-foreground mt-3 text-[13px]">{{ outdated ? '正在显示已有资料，等待更新。' : '' }}游戏内的数据到 {{ report.observed_at ? readAt(report.observed_at, now) : '未知时间' }}。</p>
        </Block>
        <DrawDigest v-if="hypergryph" />
        <Block v-else title="寻访摘要"><p class="text-muted-foreground">抽卡统计需要鹰角授权。<a href="#/accounts?login=endfield" class="text-foreground underline underline-offset-4">连接鹰角寻访</a></p></Block>
      </div>
      <div class="flex min-w-0 flex-col gap-9"><AttendanceBlock v-if="skland" /><LatestNews /></div>
    </div>
  </div>
</template>
