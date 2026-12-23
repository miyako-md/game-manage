<script setup>
import { computed, onMounted } from 'vue'
import { RefreshCwIcon } from '@lucide/vue'
import { getAttendance } from '../../../endfield-tools-api.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import Ring from '@/components/Ring.vue'
import Artwork from './Artwork.vue'
import { attendanceView, awardText, dayName, dayText } from './attendance.js'
import { timeOf } from './profile.js'
import { useRequest } from './requests.js'

/** The Skland sign-in calendar. Read only: signing in is left to Skland. */
const { data, busy, error, load } = useRequest(signal => getAttendance(signal))
onMounted(() => load())
const view = computed(() => attendanceView(data.value, error.value))
</script>
<template>
  <Block title="每日签到">
    <template #actions><Button size="sm" variant="ghost" class="-my-1.5" :disabled="busy" @click="load()"><Spinner v-if="busy" data-icon="inline-start" /><RefreshCwIcon v-else data-icon="inline-start" />刷新签到状态</Button></template>
    <Notice v-if="view.problem" class="mb-3" :title="view.observed ? '签到状态没有更新，显示上次的记录' : '没有取得签到状态'">{{ view.problem }}</Notice>
    <p v-if="!view.supported" class="text-muted-foreground">当前账号不支持读取签到。</p>
    <p v-else-if="!data && busy" role="status" class="text-muted-foreground">正在读取签到状态</p>
    <template v-else>
      <div class="flex items-center gap-4"><Ring v-if="view.count.total != null && view.calendar.length" :value="view.count.total" :max="view.calendar.length" :size="72" :stroke="5" label="本期已签到天数" :muted="view.stale"><b class="num text-2xl leading-none" aria-hidden="true">{{ view.count.total }}</b></Ring><div class="min-w-0"><p class="text-lg font-semibold">{{ view.title }}</p>
      <p class="text-muted-foreground text-[13px]">{{ view.count.total != null ? `本期已签 ${view.count.total} 天，共 ${view.calendar.length} 天` : view.count.known ? `至少已签 ${view.count.known} 天，本期总数未知` : '本期已签天数未知' }}</p>
      <p v-if="view.data?.today_award" class="mt-1.5 flex items-center gap-2"><Artwork :src="view.data.today_award.icon_url" :name="view.data.today_award.name" class="size-7" />{{ view.stale ? '上次记录的' : '今日' }}奖励：{{ awardText(view.data.today_award) }}</p>
      <p v-else-if="view.awards.length" class="mt-1.5">已领取的奖励：{{ view.awards.map(awardText).join('、') }}</p>
      <p v-if="view.data?.signed_at" class="mt-1 text-[13px]">签到于 {{ timeOf(view.data.signed_at) }}</p></div></div>
      <ol v-if="view.calendar.length" class="mt-3 flex flex-wrap gap-1" aria-hidden="true"><li v-for="(row, index) in view.calendar" :key="index" class="flex size-6 items-center justify-center rounded-sm text-[11px]" :class="[row.done === true ? 'bg-[color-mix(in_oklab,var(--line)_38%,var(--background))]' : row.done === false ? 'bg-muted text-muted-foreground' : 'text-muted-foreground border border-dashed', index === view.today && 'outline-foreground outline-2']" :title="`${dayName(row.day ?? index + 1)}，${dayText(row.done)}`">{{ row.day ?? index + 1 }}</li></ol>
      <details v-if="view.calendar.length || view.records.length" class="mt-4"><summary class="cursor-pointer font-medium pointer-coarse:py-[11px]">签到日历与记录</summary>
        <ul class="mt-1"><li v-for="(row, index) in view.calendar" :key="index" class="flex flex-wrap justify-between gap-x-3 border-b py-1.5"><span>{{ dayName(row.day) }}，{{ awardText(row) }}</span><span class="text-muted-foreground">{{ dayText(row.done) }}{{ row.signed_at ? `，${timeOf(row.signed_at)}` : '' }}</span></li></ul>
        <template v-if="view.records.length"><h3 class="mt-3 font-medium">来源的签到记录</h3><ul><li v-for="(row, index) in view.records" :key="index" class="flex flex-wrap justify-between gap-x-3 border-b py-1.5"><span>{{ awardText(row) }}</span><span class="text-muted-foreground">{{ timeOf(row.signed_at) }}</span></li></ul></template>
      </details>
    </template>
    <p class="text-muted-foreground mt-3 text-[13px]">签到请到森空岛完成。状态观测于 {{ timeOf(view.data?.updated_at) }}{{ view.data?.fetched_at ? `，读取于 ${timeOf(view.data.fetched_at)}` : '' }}。</p>
  </Block>
</template>
