<script setup>
import { computed } from 'vue'
import { percentOf } from '../../../dashboard.js'
import { rarityParts } from '../../../endfield-reports.js'
import { staminaOf } from '@/app/stamina.js'
import { gameAddress } from '@/app/router.js'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Facts from '@/components/Facts.vue'
import Meter from '@/components/Meter.vue'
import Artwork from './Artwork.vue'
import AttendanceBlock from './AttendanceBlock.vue'
import DrawDigest from './DrawDigest.vue'
import LatestNews from './LatestNews.vue'
import MissingSource from './MissingSource.vue'
import SourceNote from './SourceNote.vue'
import { progressRows, shown, timeOf, todoNote } from './profile.js'
import { useSources } from './sources.js'

const { skland, hypergryph, profile, report, outdated, now } = useSources()
const overview = computed(() => report.value.overview || {}), base = computed(() => overview.value.base || {})
const mission = computed(() => typeof base.value.main_mission === 'string' ? base.value.main_mission.trim() : '')
const stamina = computed(() => {
  const { current = null, maximum: limit, expected_full_at } = overview.value.stamina || {}, maximum = limit > 0 ? limit : null
  return staminaOf({ hasStamina: true, value: current, maximum, percent: percentOf(current, maximum), expectedFullAt: expected_full_at, fetchedAt: profile.value?.fetched_at, stale: false }, { outdated: outdated.value, now: now.value })
})
const facts = computed(() => [['账号等级', base.value.level], ['探索等级', base.value.world_level], ['主线进度', mission.value]])
const progress = computed(() => progressRows(overview.value.progress, outdated.value))
const training = computed(() => report.value.training?.summary || {})
const counts = computed(() => [
  { tab: 'operators', label: '已记录干员', value: training.value.listed_count, note: rarityParts(training.value.rarity_counts).map(part => `${part.label} ${part.value}`).join(' · '), action: '全员练度' },
  { tab: 'regions', label: '建设地区', value: report.value.regions?.summary?.region_count, action: '地区建设' },
  { tab: 'ship', label: '帝江号房间', value: report.value.ship?.summary?.room_count, action: '帝江号' },
])
</script>
<template>
  <div class="flex flex-col gap-8">
    <SourceNote :uses="['skland', 'hypergryph']" />
    <MissingSource v-if="!skland" need="skland" shows="理智、每日和每周进度、签到，以及干员、地区建设、帝江号、光荣之路、挑战记录和蓝图收藏" />
    <div class="grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_23rem]">
      <div class="flex min-w-0 flex-col gap-8">
        <DataState v-if="skland" :snapshot="profile" name="森空岛档案" :now="now">
          <Block title="档案" :note="base.role_id ? `UID ${base.role_id}` : ''">
            <div class="grid gap-x-10 gap-y-5 sm:grid-cols-2">
              <div class="sm:order-2"><p class="text-muted-foreground">理智</p>
                <div class="flex items-baseline justify-between gap-3"><p :class="stamina.state === 'old' && 'text-muted-foreground'"><b class="text-4xl font-semibold">{{ stamina.value ?? '—' }}</b><span class="text-muted-foreground"> / {{ stamina.maximum ?? '—' }}</span></p><span class="text-right text-[13px]" :class="stamina.state === 'full' ? 'text-now font-medium' : 'text-muted-foreground'">{{ stamina.text }}</span></div>
                <Meter class="mt-2" :value="stamina.value" :max="stamina.maximum" game="endfield" label="理智" :class="stamina.state === 'old' && 'opacity-45'" /></div>
              <div><div class="flex items-center gap-3 pb-2"><Artwork :src="base.avatar_url" :name="base.name || '管理员'" class="size-12 text-lg" /><p class="min-w-0 text-lg font-semibold [overflow-wrap:anywhere]">{{ base.name || '昵称未知' }}</p></div><Facts :rows="facts" /></div>
            </div>
          </Block>
          <Block title="每日、每周与通行证">
            <ul v-if="progress.length" class="grid gap-x-10 sm:grid-cols-2"><li v-for="row in progress" :key="row.key" class="border-b py-2.5">
              <div class="flex flex-wrap items-baseline justify-between gap-x-3"><span class="font-medium">{{ row.label }}</span><span><b class="font-semibold" :class="row.current == null ? 'text-muted-foreground' : 'text-lg'">{{ row.current ?? '未知' }}</b><span class="text-muted-foreground"> / {{ row.total ?? '未知' }}</span></span></div>
              <Meter class="mt-1.5" :value="row.current" :max="row.total" game="endfield" :label="row.label" :class="outdated && 'opacity-45'" /><p class="mt-1 text-[13px]" :class="row.done ? 'text-ok font-medium' : 'text-muted-foreground'">{{ row.note || '剩余数量未知' }}</p>
            </li></ul>
            <p v-else class="text-muted-foreground border-b py-3">来源没有提供进度。</p>
            <p class="mt-2.5">{{ todoNote(overview, outdated) }}</p>
          </Block>
          <Block title="记录概况">
            <ul class="grid gap-x-10 sm:grid-cols-3"><li v-for="row in counts" :key="row.tab" class="border-b"><a :href="gameAddress('endfield', row.tab)" class="group focus-visible:ring-ring/50 block rounded-sm py-2.5 outline-none focus-visible:ring-3" :aria-label="`${row.label} ${shown(row.value)}，打开${row.action}`"><span class="text-muted-foreground flex justify-between gap-2 text-[13px]">{{ row.label }}<span class="group-hover:text-foreground underline underline-offset-4">{{ row.action }}</span></span><b class="block text-2xl font-semibold">{{ shown(row.value) }}</b><span v-if="row.note" class="text-muted-foreground text-[13px]">{{ row.note }}</span></a></li></ul>
          </Block>
          <p class="text-muted-foreground text-[13px]">来自森空岛档案{{ outdated ? '，正在显示已有资料，等待更新' : '' }}。游戏内观测于 {{ timeOf(report.observed_at) }}，同步于 {{ timeOf(profile.fetched_at || report.fetched_at) }}（北京时间）。</p>
        </DataState>
        <DrawDigest v-if="hypergryph" />
        <Block v-else title="寻访摘要"><p class="text-muted-foreground">抽卡统计需要鹰角授权。<a href="#/accounts?login=endfield" class="text-foreground underline underline-offset-4">连接鹰角寻访</a></p></Block>
      </div>
      <div class="flex min-w-0 flex-col gap-8"><AttendanceBlock v-if="skland" /><LatestNews /></div>
    </div>
  </div>
</template>
