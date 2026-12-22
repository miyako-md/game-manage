<script setup>
import { computed, ref } from 'vue'
import { CheckIcon } from '@lucide/vue'
import { summaryFor } from '../../../dashboard.js'
import { roleArtwork } from '../../../game-visuals.js'
import { characterIcon } from '../../../wuwa-icons.js'
import { expProgress } from '../../../wuwa-charts.js'
import { count, fieldLabels, value } from '../../../wuwa-display.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Facts from '@/components/Facts.vue'
import Meter from '@/components/Meter.vue'
import { readAt } from '@/app/format.js'
import { gameAddress } from '@/app/router.js'
import { staminaOf } from '@/app/stamina.js'
import AccountSheet from './AccountSheet.vue'
import GameIcon from './GameIcon.vue'
import { trusted } from './account.js'
import { useWuwa } from './data.js'
import { cycleRows, explorationOf } from './overview.js'

const { snaps, roles, now, capabilities, id } = useWuwa()
// Only stamina needs its own time here; the header and 数据状态 tell when the rest was read.
const readTime = computed(() => snaps.value.stamina?.payload && snaps.value.stamina.fetched_at ? `读取于 ${readAt(snaps.value.stamina.fetched_at, now.value)}` : '')
const stamina = computed(() => staminaOf(summaryFor({ game_id: id, capabilities: capabilities.value }, snaps.value), { outdated: !trusted(snaps.value.stamina), now: now.value }))
const urgent = computed(() => stamina.value.state === 'full' || (stamina.value.state === 'filling' && stamina.value.percent >= 90))
const cycles = computed(() => cycleRows(snaps.value.progress?.payload, { current: trusted(snaps.value.progress), now: now.value }))
const account = computed(() => snaps.value.account?.payload), profile = computed(() => account.value?.extra?.profile || {}), exp = computed(() => expProgress(profile.value)), sheet = ref(false)
const STATS = ['world_level', 'active_days', 'achievement_count', 'achievement_star']
const lead = computed(() => roles.value.find(role => role.is_main || role.extra?.is_main_role === true))
const dock = computed(() => { const data = snaps.value.calabash?.payload || {}; return [['数据坞等级', data.level], ['基础捕获率', data.base_catch], ['捕获品质', data.catch_quality], ['声骸经验', data.cur_exp], ['收集数', data.max_count]].map(([label, item]) => [label, item == null || item === '' ? null : count(item)]) })
const map = computed(() => explorationOf(snaps.value.exploration?.payload))
</script>
<template>
  <div class="grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_23rem]">
    <div class="flex min-w-0 flex-col gap-8">
      <Block title="结晶波片" :note="readTime"><DataState :snapshot="snaps.stamina" name="体力" :now="now">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1"><p :class="stamina.state === 'old' && 'text-muted-foreground'"><b class="text-4xl font-semibold">{{ stamina.value ?? '未知' }}</b><span class="text-muted-foreground text-base"> / {{ stamina.maximum ?? '未知' }}</span></p><p :class="urgent ? 'text-now font-medium' : 'text-muted-foreground'">{{ stamina.state === 'filling' && urgent ? '接近回满，' : '' }}{{ stamina.text }}</p></div>
        <Meter class="mt-2" :value="stamina.value" :max="stamina.maximum" :game="id" label="结晶波片" :class="stamina.state === 'old' && 'opacity-45'" />
      </DataState></Block>

      <Block title="周期进度"><DataState :snapshot="snaps.progress" name="周期进度" :empty="snaps.progress?.payload != null && !cycles.length ? true : undefined" :now="now">
        <ul><li v-for="(row, index) in cycles" :key="index" class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-1 border-b py-2.5 sm:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)_8rem_8rem]">
          <span class="font-medium [overflow-wrap:anywhere]">{{ row.name }}</span>
          <Meter v-if="row.total != null" class="max-sm:order-last max-sm:col-span-2" :value="row.value" :max="row.total" :game="id" :label="row.name" /><span v-else class="hidden sm:block" />
          <span class="text-right"><span v-if="row.value == null" class="text-muted-foreground">未知</span><b v-else class="font-semibold">{{ count(row.value) }}</b><span v-if="row.total != null" class="text-muted-foreground"> / {{ count(row.total) }}</span></span>
          <span class="text-right text-[13px] max-sm:col-span-2 max-sm:text-left"><span v-if="row.done" class="text-ok inline-flex items-center gap-1 font-medium"><CheckIcon class="size-4" aria-hidden="true" />已完成</span><span v-if="row.done && row.note" class="text-muted-foreground sm:hidden">，</span><span v-if="row.note" class="text-muted-foreground" :class="row.done && 'sm:block'">{{ row.note }}</span></span>
        </li></ul>
      </DataState></Block>

      <Block title="探索收集"><template #actions><Button as="a" size="sm" variant="outline" :href="gameAddress(id, 'exploration')">各区域进度</Button></template><DataState :snapshot="snaps.exploration" name="探索进度" :empty="snaps.exploration?.payload != null && map.empty ? true : undefined" :now="now">
        <ul class="grid gap-x-8 sm:grid-cols-2"><li v-for="region in map.regions" :key="region.name" class="border-b py-2.5"><p class="flex items-baseline justify-between gap-3"><span class="[overflow-wrap:anywhere]">{{ region.name }}</span><span v-if="region.progress == null" class="text-muted-foreground">未知</span><b v-else class="text-lg font-semibold">{{ region.progress }}%</b></p><Meter class="mt-1" :value="region.progress" :max="100" :game="id" :label="region.name + '的探索度'" /></li></ul>
        <p v-if="map.total != null" class="mt-3">已收录残象 <b class="font-semibold">{{ count(map.total) }}</b> 只</p>
      </DataState></Block>
    </div>

    <div class="grid min-w-0 items-start gap-8 md:max-xl:grid-cols-2">
      <Block title="账号档案"><template #actions><Button v-if="account" size="sm" variant="outline" @click="sheet = true">完整档案</Button></template><DataState :snapshot="snaps.account" name="账号档案" :now="now">
        <div class="flex items-center gap-3"><GameIcon v-if="lead" size="lg" :name="lead.name" :candidates="[...roleArtwork(lead), characterIcon(lead.role_id)]" /><div class="min-w-0"><p class="text-lg font-semibold [overflow-wrap:anywhere]">{{ account.nickname || '名称未提供' }}<Badge v-if="profile.unlock === false" variant="outline" class="ml-2">未解锁</Badge></p><p v-if="lead" class="text-muted-foreground text-[13px]">当前主角是{{ lead.name }}</p></div></div>
        <div class="mt-3 flex items-baseline justify-between gap-3"><p>{{ profile.level_name || '联觉等级' }} <b class="text-2xl font-semibold">{{ value(account.level) }}</b></p><p v-if="exp" class="text-muted-foreground text-[13px]">经验 {{ count(exp.cur) }} / {{ count(exp.max) }}</p></div>
        <Meter v-if="exp" class="mt-1.5" :value="exp.cur" :max="exp.max" :game="id" label="升级经验" />
        <Facts class="mt-2" :rows="STATS.map(key => [fieldLabels[key], profile[key] == null ? null : count(profile[key])])" />
      </DataState></Block>
      <Block title="数据坞"><DataState :snapshot="snaps.calabash" name="数据坞" :now="now"><Facts :rows="dock" /></DataState></Block>
    </div>
    <AccountSheet v-if="account" v-model:open="sheet" :account="account" />
  </div>
</template>
