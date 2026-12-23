<script setup>
import { computed, ref } from 'vue'
import { SlidersHorizontalIcon } from '@lucide/vue'
import { capabilityLabel, friendlyDataError } from '../../cloud-display.js'
import { Button } from '@/components/ui/button'
import Notice from '@/components/Notice.vue'
import { gameAddress } from '@/app/router.js'
import { readAt } from '@/app/format.js'
import { useWorkspace } from '@/app/workspace.js'
import AdminTools from './AdminTools.vue'
import Board from './Board.vue'
import Closing from './Closing.vue'
import Customize from './Customize.vue'
import Daily from './Daily.vue'
import Deadlines from './Deadlines.vue'
import DrawSummary from './DrawSummary.vue'
import Hero from './Hero.vue'
import News from './News.vue'
import StaminaList from './StaminaList.vue'
import Timetable from './Timetable.vue'
import Welcome from './Welcome.vue'
import { openEvents, timetable } from './model.js'

const { state, cards, overview, now, marks, planner, isAdmin, refreshPage } = useWorkspace()
const customizing = ref(false), list = ref(null)
const loading = computed(() => state.loading || state.overviewLoading)
const events = computed(() => openEvents(cards.value, overview.snapshots.value, marks, now.value))
const rows = computed(() => timetable({ cards: cards.value, events: events.value, tasks: planner.saved.value.tasks, now: now.value, shows: planner.shows }))
const inTimetable = computed(() => ['tasks', 'events', 'games'].some(planner.shows))
const failures = computed(() => cards.value.filter(card => !card.expired && (card.error || card.source?.state === 'error')))
const publicIssues = computed(() => cards.value.flatMap(card => (overview.publicIssues.value[card.game_id] || []).map(issue => ({ ...issue, card }))))
const side = computed(() => ['games', 'gacha', 'deadlines'].some(planner.shows))
</script>
<template>
  <div>
    <Hero v-if="planner.shows('hero') && cards.length" :cards="cards" :rows="rows" :now="now" :loading="loading" />
    <div class="wrap flex flex-col gap-10" :class="planner.shows('hero') && cards.length ? 'pt-10' : 'pt-16 md:pt-9'">
      <h1 v-if="!planner.shows('hero') || !cards.length" class="title text-3xl">今日</h1>
      <div v-if="planner.failed.value || marks.failed.value || cards.some(card => card.expired) || failures.length || publicIssues.length" class="flex flex-col gap-3">
        <Notice v-if="planner.failed.value || marks.failed.value" tone="warning">浏览器无法保存，更改只在这个页面有效。</Notice>
        <Notice v-for="card in cards.filter(card => card.expired)" :key="'expired-' + card.game_id" tone="warning" :title="`${card.display_name}授权已过期${card.summary.fetchedAt ? `，数据停在${readAt(card.summary.fetchedAt, now)}` : ''}`">重新验证后会继续同步，已有记录不受影响。<template #action><Button as="a" size="sm" :href="`#/accounts?login=${card.game_id}`">重新授权</Button></template></Notice>
        <Notice v-for="card in failures" :key="'failed-' + card.game_id" tone="warning" :title="`${card.display_name}同步失败，显示上次的数据`">{{ friendlyDataError(card.error) || '来源暂时没有响应。' }}<template v-if="card.source?.consecutive_failures">已连续失败 {{ card.source.consecutive_failures }} 次。</template><template #action><Button as="a" size="sm" variant="outline" :href="gameAddress(card.game_id)">查看</Button></template></Notice>
        <Notice v-for="issue in publicIssues" :key="issue.card.game_id + issue.capability">{{ issue.card.display_name }}的{{ capabilityLabel(issue.capability) }}：{{ issue.message }}{{ issue.retained ? '正在显示已有资料。' : '' }}</Notice>
      </div>

      <Welcome v-if="!cards.length && !loading" />
      <template v-else>
        <div v-if="planner.shows('hero') || planner.shows('tasks')" class="grid items-start gap-8" :class="planner.shows('hero') && planner.shows('tasks') && 'xl:grid-cols-[minmax(0,1fr)_25rem]'">
          <Board v-if="planner.shows('hero')" :cards="cards" :rows="rows" :events="events" :now="now" :loading="loading" @jump="id => list?.jump(id)" />
          <Daily v-if="planner.shows('tasks')" :cards="cards" :rows="rows" />
        </div>
        <Closing v-if="planner.shows('events')" :events="events" :snapshots="overview.snapshots.value" :now="now" :loading="loading" />
        <div class="grid items-start gap-8" :class="inTimetable && side && 'xl:grid-cols-[minmax(0,1fr)_25rem]'">
          <Timetable v-if="inTimetable" ref="list" :rows="rows" :now="now" :loading="loading" :can-add="planner.shows('tasks')" />
          <div v-if="side" class="grid gap-8 md:max-xl:grid-cols-2" :class="!inTimetable && 'xl:grid-cols-2'">
            <StaminaList v-if="planner.shows('games')" :cards="cards" :now="now" />
            <DrawSummary v-if="planner.shows('gacha')" :cards="cards" :now="now" />
            <Deadlines v-if="planner.shows('deadlines')" :events="events" :now="now" :loading="loading" />
          </div>
        </div>
        <News v-if="planner.shows('news')" :cards="cards" :snapshots="overview.snapshots.value" :now="now" :loading="loading" />
      </template>
      <AdminTools v-if="isAdmin" :now="now" @collected="refreshPage" />
      <div v-if="cards.length" class="flex flex-wrap items-center gap-x-4 gap-y-2"><Button variant="outline" size="sm" @click="customizing = true"><SlidersHorizontalIcon data-icon="inline-start" />自定义今日</Button><p class="text-muted-foreground text-[13px]">数据来自{{ cards.map(card => `${card.display_name}的${card.entry.source}（${card.entry.name}）`).join('、') }}</p></div>
    </div>
    <Customize v-model:open="customizing" />
  </div>
</template>
