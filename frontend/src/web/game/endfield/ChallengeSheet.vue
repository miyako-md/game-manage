<script setup>
import { computed, ref, watch } from 'vue'
import { ChevronDownIcon, StarIcon } from '@lucide/vue'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import ChallengeGroups from './ChallengeGroups.vue'
import Numbers from '../progress/Numbers.vue'
import { NAMES, passText, starsText } from './challenges.js'
import { rows, timeOf } from './profile.js'
/** Everything one kind of challenge has on record: seasons with their weeks and the honours, monuments, or crisis rounds. */
const props = defineProps({ kind: { type: String, required: true }, reports: { type: Object, required: true } })
const emit = defineEmits(['close'])
// The sheet keeps its content while it slides out.
const shown = ref('war')
watch(() => props.kind, kind => { if (kind) shown.value = kind }, { immediate: true })
const report = computed(() => props.reports[shown.value])
const facts = computed(() => { const { listed_count, highest, challenge_count } = report.value.summary; return [['已记录', listed_count], ...(shown.value === 'crisis' ? [['历史最高值', highest], ['挑战次数', challenge_count]] : rows(report.value.honors).length ? [['荣誉', report.value.honors.length]] : [])] })
const period = record => record.start_at || record.end_at ? `${timeOf(record.start_at)} 至 ${timeOf(record.end_at)}` : ''
// Small whole numbers read faster as stars. The source gives no limit, so none is drawn.
const glyphs = stars => Number.isInteger(stars) && stars > 0 && stars <= 6 ? stars : 0
</script>
<template>
  <Sheet :open="!!kind" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="line-endfield gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="title text-xl">{{ NAMES[shown] }}</SheetTitle><SheetDescription>只有来源这次返回的记录，不代表完整历史。</SheetDescription></SheetHeader>
      <div class="focus-visible:ring-ring/50 flex flex-1 flex-col gap-6 overflow-y-auto overscroll-contain px-5 py-5 outline-none focus-visible:ring-3 focus-visible:ring-inset" tabindex="0" role="region" :aria-label="`${NAMES[shown]}的明细`">
        <Numbers :rows="facts" />
        <p v-if="!report.records.length" class="text-muted-foreground">来源读取成功，没有{{ NAMES[shown] }}的记录。</p>
        <table v-else-if="shown === 'crisis'" class="w-full"><caption class="sr-only">危机合约的记录</caption><thead class="text-muted-foreground text-left text-[13px]"><tr class="border-b"><th scope="col" class="py-1.5 font-normal">轮次</th><th scope="col" class="px-2 text-right font-normal">结果</th><th scope="col" class="pl-6 font-normal">通关状态</th></tr></thead>
          <tbody><tr v-for="record in report.records" :key="record.key" class="border-b"><th scope="row" class="py-2.5 pr-2 text-left font-medium [overflow-wrap:anywhere]">{{ record.title }}<span v-if="period(record)" class="text-muted-foreground block text-[13px] font-normal">{{ period(record) }}</span></th><td class="px-2 text-right"><b v-if="record.result != null" class="num text-xl">{{ record.result }}</b><span v-else class="text-muted-foreground">未知</span></td><td class="pl-6" :class="record.passed === true ? 'text-ok font-medium' : record.passed == null && 'text-muted-foreground'">{{ passText(record.passed) }}</td></tr></tbody></table>
        <div v-else :aria-label="shown === 'war' ? '各赛季' : '各丰碑'" role="group">
          <details v-for="(record, index) in report.records" :key="record.key" class="group/record border-b first:border-t" :open="!index">
            <summary class="focus-visible:ring-ring/50 flex min-h-14 cursor-pointer list-none items-center gap-3 rounded-sm py-2.5 outline-none focus-visible:ring-3 [&::-webkit-details-marker]:hidden"><span class="min-w-0 flex-1"><span class="block font-semibold [overflow-wrap:anywhere]">{{ record.title }}</span><span class="text-muted-foreground block text-[13px]">{{ [period(record), record.stages].filter(Boolean).join('，') }}</span></span><span v-if="shown === 'war'" class="shrink-0" :class="record.stars == null ? 'text-muted-foreground' : 'font-semibold'">{{ starsText(record.stars) }}</span><ChevronDownIcon class="text-muted-foreground size-4 shrink-0 transition-transform group-open/record:rotate-180" aria-hidden="true" /></summary>
            <div class="grid gap-5 pb-4">
              <section v-for="(week, number) in rows(record.weeks)" :key="week.id ?? number"><h3 class="mb-2 flex justify-between gap-3 font-semibold text-(--line-text)"><span class="[overflow-wrap:anywhere]">{{ week.name || `第 ${number + 1} 轮` }}</span><span class="shrink-0">{{ starsText(week.stars) }}</span></h3><ChallengeGroups v-if="rows(week.groups).length" :groups="week.groups" /><p v-else class="text-muted-foreground">来源没有提供关卡明细。</p></section>
              <div v-if="rows(record.groups).length"><ChallengeGroups :groups="record.groups" /></div>
              <p v-if="!rows(record.weeks).length && !rows(record.groups).length" class="text-muted-foreground">来源没有提供关卡明细。</p>
            </div>
          </details>
        </div>
        <section v-if="shown === 'war' && rows(report.honors).length" aria-label="已有荣誉"><h3 class="title mb-2 text-lg">已有荣誉</h3>
          <ul class="grid gap-x-8 sm:grid-cols-2"><li v-for="(honor, index) in report.honors" :key="index" class="flex items-center justify-between gap-3 border-t py-2"><div class="min-w-0"><p class="text-sm font-medium [overflow-wrap:anywhere]">{{ honor.name || '未命名荣誉' }}</p><p class="text-muted-foreground text-xs">{{ honor.first_pass_at ? timeOf(honor.first_pass_at).slice(0, 10) : '首次通关时间未知' }}</p></div><span v-if="glyphs(honor.stars)" class="flex shrink-0 gap-0.5 text-(--line-text)" role="img" :aria-label="starsText(honor.stars)"><StarIcon v-for="star in glyphs(honor.stars)" :key="star" class="size-3.5 fill-current" /></span><span v-else class="text-muted-foreground shrink-0 text-[13px]">{{ starsText(honor.stars) }}</span></li></ul>
        </section>
      </div>
    </SheetContent>
  </Sheet>
</template>
