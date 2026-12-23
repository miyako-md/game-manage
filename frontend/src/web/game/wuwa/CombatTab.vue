<script setup>
import { computed, ref } from 'vue'
import { BookOpenIcon } from '@lucide/vue'
import { parseBeijingTime } from '../../../calendar.js'
import { friendlyDataError } from '../../../cloud-display.js'
import { collectionState } from '../../../snapshot-state.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import { wuwaArt } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import ModeCard from '../progress/ModeCard.vue'
import CombatSheet from './CombatSheet.vue'
import { MODES, bossGroups, hologramRows, lastSeason, seasonName, slashRows, slashZones, starsText, towerRows, towerSeasons, towerSummary } from './combat.js'
import { useWuwa } from './data.js'
import { useTowerHistory } from './tower-history.js'

// A painting for each mode, as on the official site's character pages.
const ART = { tower: '忌炎', hologram: '吟霖', slash: '守岸人' }
const { snaps, accountKey, roleNames, now, id } = useWuwa()
const snapshot = computed(() => snaps.value.combat), has = computed(() => !!snapshot.value?.payload), payload = computed(() => snapshot.value?.payload || {})
const never = computed(() => !has.value && !snapshot.value?.reading && !snapshot.value?.readError && !snapshot.value?.error && collectionState(snapshot.value) !== 'failed')
const tower = computed(() => towerSummary(payload.value.tower?.data, now.value)), bosses = computed(() => bossGroups(payload.value.hologram?.data)), zones = computed(() => slashZones(payload.value.slash?.data))
const history = useTowerHistory(accountKey, () => Math.round(parseBeijingTime(payload.value.tower?.data?.season_end_at) / 3600000))
const seasons = computed(() => towerSeasons(payload.value.tower?.data, history.items.value, now.value)), last = computed(() => lastSeason(seasons.value))
const rows = computed(() => ({ tower: towerRows(tower.value.areas), hologram: hologramRows(bosses.value), slash: slashRows(zones.value) }))
// The three parts come from three requests: each can be older than the others, or have failed alone.
const cards = computed(() => Object.entries(MODES).map(([mode, title]) => {
  const part = payload.value[mode], at = part?.fetched_at || snapshot.value?.fetched_at, issue = friendlyDataError(part?.error, part?.state), read = has.value && at ? readAt(at, now.value) : ''
  const base = { mode, title, when: read && `${read} 更新` }
  if (part?.data?.is_unlock === false) return { ...base, badge: '尚未解锁' }
  if (!rows.value[mode].length) return { ...base, when: '', opens: mode === 'tower' && seasons.value.length > 1, badge: issue ? '读取失败' : '暂无同步数据', text: !has.value ? '点“同步”后显示成绩，社区攻略现在就能看。' : issue || '来源这次没有返回内容，不代表没有打过。' }
  return { ...base, picture: wuwaArt(ART[mode], 'scene'), rows: rows.value[mode], opens: true, when: [base.when, mode === 'tower' && tower.value.ends && `深境区 ${tower.value.ends}`].filter(Boolean).join('，'),
    text: mode === 'tower' && last.value?.got != null ? `上期（${seasonName(last.value, now.value)}）${starsText(last.value)}` : '',
    alert: issue ? `${issue}显示的是${read}的旧数据。` : part?.state === 'stale' ? '这是旧数据，来源还没有更新。' : '' }
}))
/** What the side sheet shows: { mode, view: 'records' | 'guides' } */
const opened = ref(null)
</script>
<template>
  <div class="flex flex-col gap-6">
    <!-- The guides are public: they stay reachable when the private records are missing. -->
    <DataState v-if="!never" :snapshot="snapshot" name="挑战记录" :now="now" />
    <Block title="挑战" plain>
      <div class="grid gap-3.5 md:gap-[18px] lg:grid-cols-[1.45fr_1fr_1fr]">
        <ModeCard v-for="{ mode, ...card } in cards" :key="mode" v-bind="card" :game="id" @open="opened = { mode, view: 'records' }"><template #action><Button size="sm" variant="outline" class="border-white/25 bg-black/45 text-white backdrop-blur hover:bg-black/65 hover:text-white dark:bg-black/45" :aria-label="`${card.title}的社区攻略`" @click="opened = { mode, view: 'guides' }"><BookOpenIcon data-icon="inline-start" />社区攻略</Button></template></ModeCard>
      </div>
    </Block>
    <CombatSheet :opened="opened" :names="roleNames" :seasons="seasons" :history="history" :now="now" :bosses="bosses" :zones="zones" @close="opened = null" />
  </div>
</template>
