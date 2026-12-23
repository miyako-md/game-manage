<script setup>
import { computed, ref } from 'vue'
import { SlidersHorizontalIcon } from '@lucide/vue'
import { capabilityLabel, friendlyDataError } from '../../cloud-display.js'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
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
import { useStaminaList } from './stamina-list.js'

const { state, user, cards, overview, now, marks, planner, isAdmin, refreshPage } = useWorkspace()
const staminaList = useStaminaList(user), customizing = ref(false), list = ref(null)
const loading = computed(() => state.loading || state.overviewLoading)
const events = computed(() => openEvents(cards.value, overview.snapshots.value, marks, now.value))
const rows = computed(() => timetable({ cards: cards.value, events: events.value, tasks: planner.saved.value.tasks, now: now.value, shows: planner.shows }))
const inTimetable = computed(() => ['tasks', 'events', 'games'].some(planner.shows))
const failures = computed(() => cards.value.filter(card => !card.expired && (card.error || card.source?.state === 'error')))
const publicIssues = computed(() => cards.value.flatMap(card => (overview.publicIssues.value[card.game_id] || []).map(issue => ({ ...issue, card }))))
const hero = computed(() => planner.shows('hero') && cards.value.length > 0), first = computed(() => !cards.value.length && !loading.value)
const side = computed(() => staminaList.shown.value || ['gacha', 'deadlines'].some(planner.shows))
</script>
<template>
  <div>
    <Welcome v-if="first" />
    <Hero v-else-if="hero" :cards="cards" :rows="rows" :now="now" :loading="loading" />
    <div class="wrap flex flex-col gap-9 md:gap-10" :class="hero || first ? 'pt-9 md:pt-10' : 'pt-16 md:pt-9'">
      <h1 v-if="!hero && !first" class="title text-3xl md:text-[2.5rem]">今日</h1>
      <div v-if="planner.failed.value || marks.failed.value || cards.some(card => card.expired) || failures.length || publicIssues.length" class="-mb-3 flex flex-col gap-2.5">
        <Notice v-if="planner.failed.value || marks.failed.value" tone="warning">浏览器无法保存，更改只在这个页面有效。</Notice>
        <Notice v-for="card in cards.filter(card => card.expired)" :key="'expired-' + card.game_id" tone="warning" :title="`${card.display_name}授权已过期${card.summary.fetchedAt ? `，数据停在${readAt(card.summary.fetchedAt, now)}` : ''}`">重新验证后会继续同步，已有记录不受影响。<template #action><Button as="a" size="sm" :href="`#/accounts?login=${card.game_id}`">重新授权</Button></template></Notice>
        <Notice v-for="card in failures" :key="'failed-' + card.game_id" tone="warning" :title="`${card.display_name}同步失败，显示上次的数据`">{{ friendlyDataError(card.error) || '来源暂时没有响应。' }}<template v-if="card.source?.consecutive_failures">已连续失败 {{ card.source.consecutive_failures }} 次。</template><template #action><Button as="a" size="sm" variant="outline" :href="gameAddress(card.game_id)">查看</Button></template></Notice>
        <Notice v-for="issue in publicIssues" :key="issue.card.game_id + issue.capability">{{ issue.card.display_name }}的{{ capabilityLabel(issue.capability) }}：{{ issue.message }}{{ issue.retained ? '正在显示已有资料。' : '' }}</Notice>
      </div>

      <div v-if="!cards.length && !first" role="status" class="flex flex-col gap-4"><span class="sr-only">正在读取</span><Skeleton class="h-40 w-full" /><Skeleton class="h-64 w-full" /></div>
      <template v-else-if="!first">
        <div v-if="planner.shows('hero') || planner.shows('tasks')" class="grid items-start gap-7 max-xl:gap-9" :class="planner.shows('hero') && planner.shows('tasks') && 'xl:grid-cols-[minmax(0,1.85fr)_minmax(20rem,1fr)]'">
          <Board v-if="planner.shows('hero')" :cards="cards" :rows="rows" :snapshots="overview.snapshots.value" :now="now" :loading="loading" @jump="id => list?.jump(id)" />
          <Daily v-if="planner.shows('tasks')" :cards="cards" :rows="rows" />
        </div>
        <Closing v-if="planner.shows('events')" :events="events" :snapshots="overview.snapshots.value" :now="now" :loading="loading" />
        <News v-if="planner.shows('news')" :cards="cards" :snapshots="overview.snapshots.value" :now="now" :loading="loading" />
        <!-- On a wide screen the administrator's line takes the room under the timetable. -->
        <div v-if="inTimetable || side || isAdmin" class="grid items-start gap-7 max-xl:gap-9" :class="inTimetable && side && 'xl:grid-cols-[minmax(0,1.85fr)_minmax(20rem,1fr)] xl:grid-rows-[auto_1fr]'">
          <Timetable v-if="inTimetable" ref="list" :rows="rows" :now="now" :loading="loading" :can-add="planner.shows('tasks')" />
          <div v-if="side" class="grid items-start gap-7 md:max-xl:grid-cols-2" :class="inTimetable ? 'xl:col-start-2 xl:row-span-2 xl:row-start-1' : 'xl:grid-cols-2'">
            <StaminaList v-if="staminaList.shown.value" :cards="cards" :now="now" />
            <DrawSummary v-if="planner.shows('gacha')" :cards="cards" :now="now" />
            <Deadlines v-if="planner.shows('deadlines')" :events="events" :now="now" :loading="loading" />
          </div>
          <AdminTools v-if="isAdmin" :now="now" @collected="refreshPage" />
        </div>
      </template>
      <AdminTools v-else-if="isAdmin" :now="now" @collected="refreshPage" />
      <div v-if="cards.length" class="flex flex-wrap items-center gap-x-4 gap-y-2 md:-mt-3"><Button variant="outline" size="sm" @click="customizing = true"><SlidersHorizontalIcon data-icon="inline-start" />自定义今日</Button><p class="text-muted-foreground text-[13px]">数据来自{{ cards.map(card => `${card.display_name}的${card.entry.source}（${card.entry.name}）`).join('、') }}</p></div>
    </div>
    <Customize v-model:open="customizing" :stamina="staminaList.shown.value" @update:stamina="staminaList.show" />
  </div>
</template>
