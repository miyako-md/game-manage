<script setup>
import { computed, ref } from 'vue'
import { CHALLENGE_KINDS } from '../../../endfield-challenges.js'
import { friendlyDataError } from '../../../cloud-display.js'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import ChallengeGroups from './ChallengeGroups.vue'
import Figures from './Figures.vue'
import MissingSource from './MissingSource.vue'
import SourceNote from './SourceNote.vue'
import { barOf, challengeView, passText, starsText } from './challenges.js'
import { rows, timeOf } from './profile.js'
import { useSources } from './sources.js'

const { skland, combat } = useSources(), kind = ref('war')
const label = computed(() => CHALLENGE_KINDS.find(([id]) => id === kind.value)[1]), report = computed(() => challengeView(combat.value, kind.value))
const problem = computed(() => friendlyDataError(combat.value?.readError || combat.value?.error || combat.value?.poll_status?.error, combat.value?.state) || (report.value.failed ? '最近一次读取失败，还没有成功的资料。' : ''))
const facts = computed(() => [['已记录', report.value.summary?.listed_count], ...(kind.value === 'crisis' ? [['历史最高值', report.value.summary?.highest], ['挑战次数', report.value.summary?.challenge_count]] : [])])
const period = record => record.start_at || record.end_at ? `${timeOf(record.start_at)} 至 ${timeOf(record.end_at)}` : ''
// The sheet keeps its record while it slides out.
const opened = ref(null), visible = ref(false)
function open(record) { if (kind.value === 'crisis') return; opened.value = record; visible.value = true }
const weeks = computed(() => { const list = rows(opened.value?.weeks), stars = list.map(week => week.stars); return list.map((week, index) => ({ ...week, title: week.name || `第 ${index + 1} 轮`, bar: barOf(week.stars, stars, 2) })) })
</script>
<template>
  <div class="flex flex-col gap-8">
    <SourceNote :uses="['skland']" />
    <MissingSource v-if="!skland" need="skland" shows="战争、丰碑和危机三类挑战的记录" />
    <template v-else>
      <Block title="挑战记录" :note="report.fetched_at ? `${label}读取于 ${timeOf(report.fetched_at)}（北京时间）` : ''">
        <Tabs v-model="kind"><TabsList aria-label="挑战类型"><TabsTrigger v-for="[id, name] in CHALLENGE_KINDS" :key="id" :value="id" class="px-4">{{ name }}</TabsTrigger></TabsList></Tabs>
        <p v-if="combat.reading && !combat.payload" role="status" class="text-muted-foreground py-4">正在读取挑战记录</p>
        <p v-else-if="report.supported === false" class="text-muted-foreground py-4">当前账号不支持{{ label }}挑战。</p>
        <template v-else>
          <Notice v-if="problem || (report.stale && report.available)" class="mt-3" :title="report.available ? `${label}记录没有更新，显示上次的资料` : `还没有取得${label}记录`">{{ problem }}</Notice>
          <p v-else-if="!report.available" class="text-muted-foreground py-4">还没有读取过{{ label }}记录，点“同步”后显示。</p>
          <template v-if="report.available">
            <Figures :rows="facts" class="mt-4 border-b pb-3" />
            <p v-if="!report.records.length" class="text-muted-foreground border-b py-4">来源读取成功，没有{{ label }}记录。</p>
            <table v-else class="w-full"><caption class="sr-only">{{ label }}记录</caption><thead class="text-muted-foreground text-left text-[13px]"><tr class="border-b"><th scope="col" class="py-1.5 font-normal">{{ kind === 'war' ? '赛季' : kind === 'crisis' ? '轮次' : '丰碑' }}</th><th scope="col" class="w-2/5 px-2 py-1.5 font-normal">{{ kind === 'war' ? '星数' : kind === 'crisis' ? '结果' : '关卡' }}</th><th v-if="kind !== 'monument'" scope="col" class="px-2 py-1.5 font-normal max-sm:hidden">{{ kind === 'war' ? '关卡' : '通关状态' }}</th></tr></thead>
              <tbody><tr v-for="record in report.records" :key="record.key" class="border-b" :class="kind !== 'crisis' && 'hover:bg-muted/60 cursor-pointer'" @click="open(record)">
                <th scope="row" class="py-2.5 pr-2 text-left font-normal"><button v-if="kind !== 'crisis'" type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" :aria-label="`${record.title}，查看关卡`" @click.stop="open(record)">{{ record.title }}</button><p v-else class="font-medium [overflow-wrap:anywhere]">{{ record.title }}</p><p v-if="period(record)" class="text-muted-foreground text-[13px]">{{ period(record) }}</p><p v-if="kind !== 'monument'" class="text-muted-foreground text-[13px] sm:hidden">{{ kind === 'war' ? record.stages : passText(record.passed) }}</p></th>
                <td class="px-2">
                  <template v-if="kind !== 'monument'"><p v-if="(kind === 'war' ? record.stars : record.result) == null" class="text-muted-foreground">{{ kind === 'war' ? '星数未知' : '结果未知' }}</p><p v-else><b class="text-lg font-semibold">{{ kind === 'war' ? record.stars : record.result }}</b>{{ kind === 'war' ? ' 星' : '' }}</p><span v-if="record.bar != null" aria-hidden="true" class="bg-muted mt-1 block h-1.5 overflow-hidden rounded-[2px]"><span class="block h-full bg-(--line)" :style="{ width: record.bar + '%' }" /></span></template><template v-else>{{ record.stages }}</template></td>
                <td v-if="kind !== 'monument'" class="px-2 max-sm:hidden" :class="kind === 'crisis' && record.passed === true && 'text-ok font-medium'">{{ kind === 'war' ? record.stages : passText(record.passed) }}</td>
              </tr></tbody></table>
            <p class="text-muted-foreground mt-2.5 max-w-prose text-[13px]">只有来源这次返回的记录，不代表完整历史。来源没有给出上限，所以不计算完成率。{{ report.records.some(record => record.bar != null) ? '横条按已记录的最高值绘制。' : '' }}</p>
          </template>
        </template>
      </Block>
      <Block v-if="kind === 'war' && rows(report.honors).length" title="已有荣誉" :note="`${report.honors.length} 条`"><ul class="grid gap-x-10 sm:grid-cols-2"><li v-for="(honor, index) in report.honors" :key="index" class="flex items-baseline justify-between gap-3 border-b py-2.5"><div class="min-w-0"><p class="font-medium [overflow-wrap:anywhere]">{{ honor.name || '未命名荣誉' }}</p><p class="text-muted-foreground text-[13px]">首次通关 {{ timeOf(honor.first_pass_at) }}</p></div><span class="shrink-0">{{ starsText(honor.stars) }}</span></li></ul></Block>
    </template>
    <Sheet v-model:open="visible"><SheetContent class="line-endfield gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-lg"><template v-if="opened">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl leading-snug [overflow-wrap:anywhere]">{{ opened.title }}</SheetTitle><SheetDescription>{{ [opened.stars !== undefined && starsText(opened.stars), opened.stages, period(opened)].filter(Boolean).join('，') }}</SheetDescription></SheetHeader>
      <div class="flex flex-1 flex-col gap-6 focus-visible:ring-ring/50 overflow-y-auto overscroll-contain px-5 py-5 outline-none focus-visible:ring-3 focus-visible:ring-inset" tabindex="0" role="region" aria-label="关卡明细">
        <p v-if="opened.weeks && !weeks.length" class="text-muted-foreground">来源没有提供轮换明细。</p><p v-else-if="!opened.weeks && !rows(opened.groups).length" class="text-muted-foreground">来源没有提供关卡明细。</p>
        <section v-for="(week, index) in weeks" :key="week.id ?? index" class="border-foreground border-t-2 pt-2.5"><h3 class="flex justify-between gap-3 font-semibold"><span class="[overflow-wrap:anywhere]">{{ week.title }}</span><span class="shrink-0">{{ starsText(week.stars) }}</span></h3><span v-if="week.bar != null" aria-hidden="true" class="bg-muted my-2 block h-1.5 overflow-hidden rounded-[2px]"><span class="block h-full bg-(--line)" :style="{ width: week.bar + '%' }" /></span><div class="mt-2"><ChallengeGroups v-if="rows(week.groups).length" :groups="week.groups" /><p v-else class="text-muted-foreground">来源没有提供关卡明细。</p></div></section>
        <div v-if="rows(opened.groups).length"><ChallengeGroups :groups="opened.groups" /></div>
      </div></template></SheetContent></Sheet>
  </div>
</template>
