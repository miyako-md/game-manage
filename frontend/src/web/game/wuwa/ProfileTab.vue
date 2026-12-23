<script setup>
import { computed, ref } from 'vue'
import { roleArtwork } from '../../../game-visuals.js'
import { characterIcon } from '../../../wuwa-icons.js'
import { expProgress } from '../../../wuwa-charts.js'
import { count, fieldLabels, value } from '../../../wuwa-display.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Ring from '@/components/Ring.vue'
import { wuwaArt } from '@/app/art.js'
import { gameAddress } from '@/app/router.js'
import CycleCards from '../progress/CycleCards.vue'
import Numbers from '../progress/Numbers.vue'
import PlaceList from '../progress/PlaceList.vue'
import RunningEvents from '../progress/RunningEvents.vue'
import AccountSheet from './AccountSheet.vue'
import GameIcon from './GameIcon.vue'
import { trusted } from './account.js'
import { useWuwa } from './data.js'
import { cycleCards, explorationOf } from './overview.js'

const { snaps, roles, now, id } = useWuwa()
const cycles = computed(() => cycleCards(snaps.value.progress?.payload, { current: trusted(snaps.value.progress), now: now.value }))
const account = computed(() => snaps.value.account?.payload), profile = computed(() => account.value?.extra?.profile || {}), exp = computed(() => expProgress(profile.value)), sheet = ref(false)
const STATS = ['world_level', 'active_days', 'achievement_count', 'achievement_star']
const lead = computed(() => roles.value.find(role => role.is_main || role.extra?.is_main_role === true))
const dock = computed(() => { const data = snaps.value.calabash?.payload || {}; return [['数据坞等级', data.level], ['基础捕获率', data.base_catch], ['捕获品质', data.catch_quality], ['声骸经验', data.cur_exp], ['收集数', data.max_count]].map(([label, item]) => [label, item == null || item === '' ? null : count(item)]) })
const map = computed(() => explorationOf(snaps.value.exploration?.payload))
</script>
<template>
  <div class="flex flex-col gap-9">
    <div class="grid items-start gap-x-7 gap-y-9 lg:grid-cols-2">
      <Block title="日常和周常" plain><DataState :snapshot="snaps.progress" name="日常和周常" :empty="snaps.progress?.payload != null && !snaps.progress.payload.length ? true : undefined" :now="now"><CycleCards :cards="cycles" /></DataState></Block>
      <Block title="探索度" plain :note="map.total == null ? '' : `已收录残象 ${count(map.total)} 只`">
        <template #actions><Button as="a" size="sm" variant="ghost" class="-my-1.5" :href="gameAddress(id, 'exploration')">各区域进度</Button></template>
        <DataState :snapshot="snaps.exploration" name="探索进度" :empty="snaps.exploration?.payload != null && map.empty ? true : undefined" :now="now"><PlaceList v-if="map.regions.length" :rows="map.regions.map(region => ({ key: region.name, name: region.name, percent: region.progress }))" :game="id" what="探索度" /><p v-else class="panel text-muted-foreground px-4 py-5">来源没有提供地区探索度。</p></DataState>
      </Block>
    </div>
    <RunningEvents />
    <div class="grid items-start gap-x-7 gap-y-9 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
      <Block title="账号档案" :art="lead && wuwaArt(lead.name, 'scene')"><template #actions><Button v-if="account" size="sm" variant="ghost" class="-my-1.5" @click="sheet = true">完整档案</Button></template><DataState :snapshot="snaps.account" name="账号档案" :now="now">
        <div class="flex items-center gap-4"><Ring v-if="exp" :value="exp.cur" :max="exp.max" :size="72" :stroke="5" label="升级经验"><b class="num text-2xl leading-none" aria-hidden="true">{{ value(account.level) }}</b></Ring><GameIcon v-else-if="lead" size="lg" :name="lead.name" :candidates="[...roleArtwork(lead), characterIcon(lead.role_id)]" />
          <div class="min-w-0"><p class="text-lg font-semibold [overflow-wrap:anywhere]">{{ account.nickname || '名称未提供' }}<Badge v-if="profile.unlock === false" variant="outline" class="ml-2">未解锁</Badge></p><p class="text-muted-foreground text-[13px]">{{ profile.level_name || '联觉等级' }} {{ value(account.level) }}{{ exp ? `，经验 ${count(exp.cur)} / ${count(exp.max)}` : '' }}</p><p v-if="lead" class="text-muted-foreground text-[13px]">当前主角是{{ lead.name }}</p></div></div>
        <Numbers class="mt-4" :rows="STATS.map(key => [fieldLabels[key], profile[key] == null ? null : count(profile[key])])" />
      </DataState></Block>
      <Block title="数据坞"><DataState :snapshot="snaps.calabash" name="数据坞" :now="now"><Numbers :rows="dock" /></DataState></Block>
    </div>
    <AccountSheet v-if="account" v-model:open="sheet" :account="account" />
  </div>
</template>
