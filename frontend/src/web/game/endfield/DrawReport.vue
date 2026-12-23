<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { DownloadIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { exportRecords } from '../../../endfield-gacha-api.js'
import { friendlyDataError } from '../../../cloud-display.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import Fold from '@/tools/Fold.vue'
import { failedPools, gapText, useGacha } from './gacha.js'
import { shown, timeOf } from './profile.js'
import { saveJson } from './requests.js'
import { isOutdated } from './sources.js'

/** Totals of the record, how complete it is, and its export. The slot holds the parts that go into detail. */
const { view, snapshot, summary, report, pools, kinds, status } = useGacha()
const failures = computed(() => failedPools(summary.value)), unverified = computed(() => kinds.value.reduce((sum, kind) => sum + kind.unverified_records, 0))
const reason = computed(() => friendlyDataError(snapshot.value?.readError || snapshot.value?.error || snapshot.value?.poll_status?.error, snapshot.value?.state))
const facts = kind => [['六星', shown(kind.six_star)], ['五星', shown(kind.five_star)], ['平均出六星', kind.pace.average == null ? '—' : `${kind.pace.average} 抽`]]
const open = computed(() => failures.value.length + (unverified.value ? 1 : 0) + (summary.value.complete === false ? 1 : 0))
const busy = ref(false)
let gone = false
onBeforeUnmount(() => { gone = true })
async function download() {
  if (busy.value) return
  busy.value = true
  try {
    const data = await exportRecords()
    // The records belong to the character of this tab only.
    if (gone) return
    saveJson(`endfield-gacha-${view.value.account?.role_id || 'records'}.json`, data)
    toast.success(`已导出 ${data.records?.length || 0} 条记录`)
  } catch (error) { if (!gone && error.name !== 'AbortError') toast.error(error.message) } finally { busy.value = false }
}
</script>
<template>
  <Block title="抽卡记录" :note="view.account ? `鹰角通行证，${view.account.nickname || '昵称未知'}，角色编号 ${view.account.role_id}` : ''">
    <template #actions><Button v-if="view.accountId" size="sm" variant="outline" :disabled="busy" @click="download"><DownloadIcon data-icon="inline-start" />{{ busy ? '正在导出' : '导出记录' }}</Button></template>
    <Notice v-if="isOutdated(snapshot)" class="mb-3" title="抽卡记录没有更新">{{ [reason, '显示上次的数据。'].filter(Boolean).join('') }}</Notice>
    <div v-if="kinds.length" class="grid gap-x-10 gap-y-4 md:grid-cols-2">
      <section v-for="kind in kinds" :key="kind.kind" class="flex flex-wrap items-end gap-x-8 gap-y-2" :aria-label="`${kind.label}合计`">
        <div class="min-w-24"><h3 class="text-muted-foreground text-[13px]">{{ kind.label }}</h3><p class="text-muted-foreground"><b class="num text-foreground text-[2rem] leading-none">{{ shown(kind.total) }}</b>{{ kind.total == null ? '' : ' 抽' }}</p></div>
        <dl class="flex gap-x-6"><div v-for="[label, value] in facts(kind)" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="text-lg font-semibold">{{ value }}</dd></div></dl>
      </section>
    </div>
    <p v-else class="text-muted-foreground">没有抽卡记录。</p>
    <p class="text-muted-foreground mt-3 mb-4 text-[13px]"><b class="text-foreground font-medium" :class="status.tone === 'done' && 'text-ok'">{{ status.label }}</b>，同步于 {{ timeOf(view.snapshot.fetched_at) }}（北京时间）。{{ gapText(report, pools) }}</p>
    <div class="-mb-3 md:-mb-4">
      <slot />
      <Fold title="记录是否完整" :note="open ? `${open} 处还不完整` : '统计口径'">
        <ul class="mb-3 flex max-w-prose list-disc flex-col gap-2 pl-5 empty:hidden"><li v-if="summary.complete === false">还有记录没有同步完，下次同步会接着读取。</li>
          <li v-if="failures.length">部分卡池没有读取成功<ul><li v-for="item in failures" :key="item.key">{{ item.label }}：{{ item.message || '原因未知' }}</li></ul>其他卡池已正常同步，下次同步会重试。</li>
          <li v-if="unverified">另有 {{ unverified }} 条武器记录的类型不明确，没有计入统计。再次同步可以核验官方仍能查询的部分，超出查询期限的记录会保留在逐条记录中。</li></ul>
        <p class="text-muted-foreground max-w-prose text-[13px]">{{ kinds.map(kind => kind.pace.average == null ? `${kind.label}还没有抽数准确的六星，不能计算平均。` : `${kind.label}的平均只统计 ${kind.pace.count} 次抽数准确的六星。`).join('') }}干员寻访和武器申领使用不同的资源，分开统计，不相加。官方只能查询最近一段时间的记录，这里保留已经同步的部分；撤销授权后不能再读取。跨缺口、更早的记录缺失或含免费寻访时，抽数以 ≥ 表示已知的最少值，不计入平均。免费寻访是否计入保底还不确定。{{ kinds.some(kind => kind.gifts > 0) ? '额外奖励保留在逐条记录中，不计入抽数、出货和垫抽。' : '' }}</p>
      </Fold>
    </div>
  </Block>
</template>
