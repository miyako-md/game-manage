<script setup>
import { computed, ref, watch } from 'vue'
import { TrendingDownIcon, TrendingUpIcon } from '@lucide/vue'
import { friendlyDataError } from '../../../cloud-display.js'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { count, list } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Notice from '@/components/Notice.vue'
import { readAt } from '@/app/format.js'
import FieldTree from './FieldTree.vue'
import ShareBars from './ShareBars.vue'
import { useWuwa } from './data.js'
import { categoryRows, changeOf, currencies, dateText, periodGroups, periodKey, periodName } from './resources.js'

const { snaps, accountKey, now } = useWuwa()
const snapshot = computed(() => snaps.value.resources), latest = computed(() => snapshot.value?.payload?.current)
const report = ref(null), pending = ref(null), error = ref(''), failed = ref(null)
const request = useWuwaRequest(() => accountKey.value, () => { report.value = pending.value = failed.value = null; error.value = '' })
const groups = computed(() => periodGroups(snapshot.value?.payload)), periods = computed(() => groups.value.flatMap(group => group.periods))
const current = computed(() => report.value || latest.value), chosen = computed(() => periods.value.find(period => period.key === periodKey(current.value)))
const title = computed(() => chosen.value?.title || (current.value ? periodName(current.value.kind, current.value.period) : ''))
const dates = computed(() => { const { start_time, start_date, end_time, end_date } = chosen.value || {}, from = start_time || start_date, to = end_time || end_date; return from || to ? `${dateText(from) || '开始日期未提供'} 至 ${dateText(to) || '结束日期未提供'}` : '' })
// A newer reading replaces a loaded report only when both are about the same period.
watch(() => snapshot.value?.fetched_at, () => { if (!pending.value && report.value && periodKey(report.value) === periodKey(latest.value)) report.value = null })
async function select(key) {
  const period = periods.value.find(row => row.key === key)
  if (!period) return
  pending.value = period; error.value = ''; failed.value = null
  try {
    const answer = await request.run(`resources/${period.kind}/${encodeURIComponent(period.period)}`)
    if (!answer) return
    report.value = { ...answer.payload, state: 'ok', fetched_at: answer.fetched_at || answer.payload.provenance?.fetched_at }; pending.value = null
  } catch (failure) { error.value = failure.message; failed.value = period; pending.value = null }
}
const data = computed(() => current.value?.data), money = computed(() => currencies(data.value)), categories = computed(() => categoryRows(data.value))
const note = computed(() => current.value?.fetched_at ? `读取于 ${readAt(current.value.fetched_at, now.value)}` : '')
</script>
<template>
  <DataState :snapshot="snapshot" name="资源简报" :empty="snapshot?.payload != null && !data && !periods.length ? true : undefined" :now="now">
    <Block title="资源简报" plain :note="note">
      <template #actions><div class="flex items-center gap-2"><Spinner v-if="pending" /><Select :model-value="periodKey(pending || current)" @update:model-value="select"><SelectTrigger aria-label="报告周期" class="min-w-44"><span>{{ pending?.title || title || '选择周期' }}</span></SelectTrigger><SelectContent><SelectGroup v-for="group in groups" :key="group.kind"><SelectLabel>{{ group.label }}{{ group.periods.length ? '' : '：没有可用的周期' }}</SelectLabel><SelectItem v-for="period in group.periods" :key="period.key" :value="period.key">{{ period.title }}</SelectItem></SelectGroup></SelectContent></Select></div></template>
      <Notice v-if="error" tone="error" class="mb-3" :title="`${failed?.title || '这个周期'}读取失败`">{{ error }}{{ data ? '下面仍是上一份报告。' : '' }}<template #action><Button size="sm" variant="outline" @click="select(failed.key)">重试</Button></template></Notice>
      <Notice v-else-if="snapshot.payload.error" class="mb-3" :title="snapshot.payload.error">{{ friendlyDataError(snapshot.payload.error, snapshot.state) }}</Notice>
      <Notice v-if="current?.state === 'stale'" class="mb-3">这份报告没有更新，显示上次读取的数据。</Notice>
      <p v-if="pending" role="status" class="text-muted-foreground pb-2">正在读取{{ pending.title }}{{ data ? '，下面仍是上一份报告' : '' }}。</p>
      <p v-if="!data" class="panel text-muted-foreground px-4 py-5">还没有报告，请选择一个周期。</p>
      <template v-else>
        <p class="pb-3"><span class="font-semibold">{{ title }}</span>期间获得<span v-if="dates" class="text-muted-foreground">，{{ dates }}</span></p>
        <div class="grid items-start gap-3.5 md:gap-[18px] lg:grid-cols-2">
          <section v-for="item in money" :key="item.key" class="panel px-4 py-4 md:px-5" :aria-label="item.name">
            <div class="flex flex-wrap items-end justify-between gap-x-4 gap-y-1"><p><span class="text-muted-foreground block text-[13px]">{{ item.name }}</span><b class="leading-none" :class="item.total == null ? 'text-muted-foreground text-xl font-normal' : 'num text-5xl'">{{ count(item.total) }}</b></p><p class="text-muted-foreground flex items-center gap-1 text-[13px]"><TrendingUpIcon v-if="changeOf(item.change).up === true" class="size-4" aria-hidden="true" /><TrendingDownIcon v-else-if="changeOf(item.change).up === false" class="size-4" aria-hidden="true" />{{ changeOf(item.change).text }}</p></div>
            <ShareBars v-if="item.rows.length" class="mt-3 border-t" :rows="item.rows" :label="`${item.name}的来源`" shares /><p v-else class="text-muted-foreground mt-3 border-t pt-3">来源没有提供明细。</p>
          </section>
        </div>
        <div v-if="data.copy_writing || list(data.item_list).length || data.recommend" class="panel mt-3.5 grid gap-3 px-4 py-4 md:mt-[18px] md:px-5">
        <p v-if="data.copy_writing" class="max-w-prose">{{ data.copy_writing }}</p>
        <details v-if="list(data.item_list).length"><summary class="cursor-pointer font-medium pointer-coarse:py-[11px]">全部资源类别和明细</summary>
          <table v-if="categories" class="mt-2 w-full text-left"><caption class="sr-only">全部资源类别</caption><thead class="text-muted-foreground text-[13px]"><tr class="border-b"><th scope="col" class="py-2 font-normal">类别</th><th scope="col" class="w-28 text-right font-normal">数量</th><th scope="col" class="hidden pl-8 font-normal sm:table-cell">来源明细</th></tr></thead><tbody><tr v-for="(row, index) in categories" :key="index" class="border-b align-top"><th scope="row" class="py-2 font-normal">{{ row.type || '未知类别' }}<span class="text-muted-foreground block text-[13px] sm:hidden">{{ list(row.detail).map(item => `${item.type || '未知来源'} ${count(item.num)}`).join('，') || '没有明细' }}</span></th><td class="py-2 text-right font-semibold">{{ count(row.num) }}</td><td class="hidden py-2 pl-8 sm:table-cell" :class="!list(row.detail).length && 'text-muted-foreground'">{{ list(row.detail).map(item => `${item.type || '未知来源'} ${count(item.num)}`).join('，') || '没有明细' }}</td></tr></tbody></table>
          <FieldTree v-else class="mt-2" :data="data.item_list" />
        </details>
        <details v-if="data.recommend"><summary class="cursor-pointer font-medium pointer-coarse:py-[11px]">{{ data.recommend.post_title || '来源的推荐说明' }}</summary><p class="mt-2 max-w-prose whitespace-pre-wrap [overflow-wrap:anywhere]">{{ data.recommend.content || '没有正文。' }}</p></details>
        </div>
      </template>
    </Block>
  </DataState>
</template>
