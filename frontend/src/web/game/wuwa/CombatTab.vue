<script setup>
import { computed, ref } from 'vue'
import { BookOpenIcon } from '@lucide/vue'
import { friendlyDataError } from '../../../cloud-display.js'
import { count, stamp, value } from '../../../wuwa-display.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Meter from '@/components/Meter.vue'
import Notice from '@/components/Notice.vue'
import { wuwaArt } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import CombatSheet from './CombatSheet.vue'
import TeamList from './TeamList.vue'
import { MODES, bossGroups, halvesOf, slashZones, towerSummary } from './combat.js'
import { useWuwa } from './data.js'

// A painting for each mode, as on the official site's character pages.
const ART = Object.fromEntries(Object.keys(MODES).map((mode, index) => [mode, ['忌炎', '吟霖', '守岸人', '清宵'][index % 4]]))
const { snaps, roleNames, now, id } = useWuwa()
const has = computed(() => !!snaps.value.combat?.payload), payload = computed(() => snaps.value.combat?.payload || {})
const tower = computed(() => towerSummary(payload.value.tower?.data, now.value)), bosses = computed(() => bossGroups(payload.value.hologram?.data)), zones = computed(() => slashZones(payload.value.slash?.data))
// The three parts come from three requests: each can be older than the others, or have failed alone.
const sources = computed(() => Object.fromEntries(Object.keys(MODES).map(mode => {
  const part = payload.value[mode], at = part?.fetched_at || snaps.value.combat?.fetched_at, issue = friendlyDataError(part?.error, part?.state)
  return [mode, { note: has.value && at ? `读取于 ${readAt(at, now.value)}` : '', locked: part?.data?.is_unlock === false, issue: issue && `${issue}${part?.data ? `正在显示${readAt(at, now.value)}的旧数据。` : ''}`, old: !issue && part?.state === 'stale' ? '这是旧数据，来源还没有更新。' : '' }]
})))
/** What the side sheet shows: { mode, view: 'records' | 'guides', boss?, challenge? } */
const opened = ref(null)
const show = (mode, view, extra) => { opened.value = { mode, view, ...extra } }
</script>
<template>
  <div class="flex flex-col gap-8">
    <!-- The guides are public: they stay reachable when the private records are missing. -->
    <DataState :snapshot="snaps.combat" name="挑战记录" :now="now" />
    <Block v-for="(title, mode) in MODES" :key="mode" :art="wuwaArt(ART[mode], 'scene')" :title="title" :note="[mode === 'tower' && payload.tower?.data ? '深境区' : '', sources[mode].note].filter(Boolean).join('，')">
      <template #actions><div class="flex flex-wrap gap-2"><Button v-if="mode === 'tower' && payload.tower?.data && !sources.tower.locked" size="sm" variant="outline" @click="show(mode, 'records')">全部楼层</Button><Button size="sm" variant="outline" :aria-label="`${title}的社区攻略`" @click="show(mode, 'guides')"><BookOpenIcon data-icon="inline-start" />社区攻略</Button></div></template>
      <Notice v-if="sources[mode].issue || sources[mode].old" class="mb-3">{{ sources[mode].issue || sources[mode].old }}</Notice>
      <p v-if="!has" class="text-muted-foreground border-b py-4">同步后显示记录。社区攻略现在就能看。</p>
      <p v-else-if="sources[mode].locked" class="text-muted-foreground border-b py-4">尚未解锁。</p>

      <template v-else-if="mode === 'tower'">
        <p v-if="!tower.zone" class="text-muted-foreground border-b py-4">没有深境区的记录，仍然可以看社区攻略。</p>
        <div v-else class="grid items-start gap-x-10 gap-y-4 lg:grid-cols-[17rem_minmax(0,1fr)]">
          <div><p><b :class="tower.stars.got == null ? 'text-muted-foreground text-xl font-normal' : 'text-4xl font-semibold'">{{ value(tower.stars.got) }}</b><span class="text-muted-foreground text-base"> / {{ value(tower.stars.cap) }} 星</span></p><Meter class="mt-2" :value="tower.stars.got" :max="tower.stars.cap" :game="id" label="深境区总星数" />
            <dl class="mt-3 flex flex-wrap gap-x-8 gap-y-2"><div v-if="tower.floors"><dt class="text-muted-foreground text-[13px]">满星层数</dt><dd class="text-lg font-semibold">{{ value(tower.floors.full) }} / {{ tower.floors.total }}</dd></div><div v-if="tower.ends"><dt class="text-muted-foreground text-[13px]">这一期</dt><dd class="text-lg font-semibold">{{ tower.ends }}</dd><dd class="text-muted-foreground text-[13px]">北京时间 {{ stamp(payload.tower.data.season_end_at) }}</dd></div></dl></div>
          <div class="min-w-0"><ul class="border-t"><li v-for="(area, index) in tower.areas" :key="index" class="grid grid-cols-[minmax(0,8rem)_minmax(0,1fr)_4rem] items-center gap-4 border-b py-2.5"><span class="[overflow-wrap:anywhere]">{{ area.area_name || `区域 ${index + 1}` }}</span><Meter :value="area.star" :max="area.max_star" :game="id" :label="`${area.area_name || `区域 ${index + 1}`}的星数`" /><span class="text-right"><b class="font-semibold">{{ value(area.star) }}</b> / {{ value(area.max_star) }}</span></li></ul>
            <div v-if="tower.team" class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1"><span class="text-muted-foreground text-[13px]">{{ tower.team.area }}{{ tower.team.floor == null ? '' : `第 ${tower.team.floor} 层` }}的队伍</span><TeamList :team="tower.team.roles" :names="roleNames" /></div></div>
        </div>
        <p v-if="tower.others.length" class="text-muted-foreground mt-3 text-[13px]">其他分区：{{ tower.others.map(zone => `${zone.name} ${zone.got}${zone.cap == null ? '' : ` / ${zone.cap}`} 星`).join('，') }}</p>
      </template>

      <template v-else-if="mode === 'hologram'">
        <p v-if="!bosses.length" class="text-muted-foreground border-b py-4">来源没有提供挑战记录。</p>
        <table v-else class="w-full text-left"><caption class="sr-only">每位首领难度最高的记录</caption><thead class="text-muted-foreground text-[13px]"><tr class="border-b"><th scope="col" class="py-2 font-normal">首领（{{ bosses.length }}）</th><th scope="col" class="w-20 text-right font-normal">最高难度</th><th scope="col" class="w-24 text-right font-normal">通关时间</th><th scope="col" class="hidden pl-8 font-normal md:table-cell">队伍</th></tr></thead>
          <tbody><tr v-for="boss in bosses" :key="boss.key" class="hover:bg-muted/60 cursor-pointer border-b" @click="show(mode, 'records', { boss: boss.key })"><th scope="row" class="py-2.5 font-normal"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none hover:underline focus-visible:ring-3" @click.stop="show(mode, 'records', { boss: boss.key })">{{ boss.name }}</button><span class="text-muted-foreground block text-[13px]">{{ boss.records.length }} 条记录</span></th><td class="text-right text-lg font-semibold">{{ value(boss.best.difficulty) }}</td><td class="text-right" :class="boss.best.pass_time == null && 'text-muted-foreground'">{{ value(boss.best.pass_time) }}</td><td class="hidden pl-8 md:table-cell"><TeamList :team="boss.best.roles || []" :names="roleNames" compact /></td></tr></tbody></table>
      </template>

      <template v-else>
        <p v-if="!zones.length" class="text-muted-foreground border-b py-4">来源没有提供海墟记录。</p>
        <section v-for="(zone, index) in zones" :key="index" class="mt-5 first-of-type:mt-0" :aria-label="zone.name">
          <div class="flex flex-wrap items-baseline justify-between gap-x-4"><h3 class="font-medium">{{ zone.name }}<Badge v-if="zone.best" variant="secondary" class="ml-2">最高评级 {{ zone.best }}</Badge></h3><p><b :class="zone.all_score == null ? 'text-muted-foreground font-normal' : 'text-2xl font-semibold'">{{ count(zone.all_score) }}</b><span class="text-muted-foreground"> / {{ count(zone.max_score) }}</span></p></div>
          <Meter class="mt-1" :value="zone.all_score" :max="zone.max_score" :game="id" :label="zone.name + '的得分'" />
          <ul class="mt-1"><li v-for="(challenge, number) in zone.challenges" :key="number" class="grid grid-cols-[minmax(0,1fr)_auto_3.5rem] items-center gap-x-4 gap-y-1 border-b py-2.5 md:grid-cols-[minmax(0,11rem)_6rem_3.5rem_minmax(0,1fr)]"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left underline-offset-4 outline-none hover:underline focus-visible:ring-3" @click="show(mode, 'records', { challenge: [index, number] })">{{ challenge.challenge_name || `挑战 ${number + 1}` }}</button><b class="text-right" :class="challenge.score == null ? 'text-muted-foreground font-normal' : 'font-semibold'">{{ count(challenge.score) }}</b><span class="text-right" :class="challenge.rank == null && 'text-muted-foreground'">{{ challenge.rank == null ? '未评级' : challenge.rank }}</span><div class="flex flex-wrap gap-x-5 gap-y-1 max-md:col-span-3 md:pl-6"><div v-for="half in halvesOf(challenge).filter(row => row.team.length)" :key="half.name" class="flex items-center gap-2"><span class="text-muted-foreground text-[13px]">{{ half.name }}</span><TeamList :team="half.team.slice(0, 3)" :names="roleNames" compact /></div></div></li></ul>
        </section>
      </template>
    </Block>
    <CombatSheet :opened="opened" :payload="payload" :names="roleNames" :bosses="bosses" :zones="zones" @close="opened = null" />
  </div>
</template>
