<script setup>
import { computed, ref } from 'vue'
import { DownloadIcon, RefreshCwIcon, UploadIcon } from '@lucide/vue'
import { ledgerDate, poolLabel, requirementLabel, resultLabel } from '../../../nte-gacha-api.js'
import { countText } from '../../../gacha-analytics.js'
import { nteRewardIcon } from '../../../nte-icons.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import Notice from '@/components/Notice.vue'
import Fold from '@/tools/Fold.vue'
import PoolStats from '@/tools/PoolStats.vue'
import Choice from './Choice.vue'
import LedgerExport from './LedgerExport.vue'
import LedgerImport from './LedgerImport.vue'
import LedgerRule from './LedgerRule.vue'
import Thumb from './Thumb.vue'
import { PAGE } from './ledger.js'
import { pityGauge, pityText, takesRule } from './model.js'

/** The pulls the reader imported, behind lines that open. `ledger` is the state of ledger.js. */
const props = defineProps({ ledger: { type: Object, required: true } }), importing = defineModel('importing', { type: Boolean })
const { state, read, readRecords, show } = props.ledger
const exporting = ref(false), rulePool = ref(''), message = ref('')
const pools = computed(() => state.summary?.pools || []), choices = computed(() => [['', '全部卡池'], ...pools.value.map(row => [row.pool_id, poolLabel(row.pool_id)])])
function imported({ imported: added, duplicates }) { importing.value = false; message.value = `导入完成：新增 ${added ?? 0} 条，重复 ${duplicates ?? 0} 条。`; state.offset = 0; read() }
function ruled() { rulePool.value = ''; message.value = '规则已保存。'; read() }
// A page holds up to 100 records; the first ones are enough at a glance.
const FIRST = 10, whole = ref(false)
const pages = computed(() => Math.max(1, Math.ceil((state.total || 0) / PAGE))), current = computed(() => Math.floor(state.offset / PAGE) + 1)
const picture = row => nteRewardIcon({ id: row.reward_id, name: row.reward_name, type: row.reward_type })
// The pool list counts an unknown number of pulls as 0; the statistics say that it is unknown.
function pullsText(row) {
  const known = state.summary.analytics?.pools?.find(pool => pool.id === row.pool_id), text = known ? countText(known.total, known.coverage) : String(row.total_pulls ?? '未知')
  return text === '未知' ? '计数抽取的次数未知' : `计数抽取 ${text} 次`
}
const details = row => [row.pity?.basis, ...(row.pity?.missing_requirements || [])].filter(Boolean).map(requirementLabel)
</script>
<template>
  <Block title="逐抽账本" :note="state.summary ? `已保存 ${state.summary.total_records} 条记录` : ''">
    <template #actions><div class="flex flex-wrap gap-2"><Button size="sm" @click="importing = true"><UploadIcon data-icon="inline-start" />导入记录</Button><Button size="sm" variant="outline" :disabled="!state.summary?.total_records" @click="exporting = true"><DownloadIcon data-icon="inline-start" />导出</Button><Button size="sm" variant="ghost" :disabled="state.loading" @click="read"><RefreshCwIcon data-icon="inline-start" />刷新</Button></div></template>
    <p class="text-muted-foreground" :class="(!state.summary || state.summary.total_records || state.error || message) && 'pb-3'">{{ state.summary && !state.summary.total_records ? '还没有逐抽记录。可以导入逐抽历史导出文件、账本备份、截图或录屏。' : '' }}这里只有你自己导入的逐条记录，和社区统计分开计算。</p>
    <Notice v-if="message" class="mb-3">{{ message }}<template #action><Button size="sm" variant="ghost" @click="message = ''">知道了</Button></template></Notice>
    <Notice v-if="state.error" tone="error" class="mb-3" :title="state.summary ? '账本没有更新，显示上次读取的内容' : '账本读取失败'">{{ state.error }}<template #action><Button size="sm" variant="outline" @click="read">重新读取</Button></template></Notice>
    <p v-if="!state.summary && state.loading" role="status" class="text-muted-foreground flex items-center gap-2 py-3"><Spinner />正在读取账本</p>
    <div v-else-if="state.summary?.total_records" class="-mb-3 md:-mb-4">
      <Fold title="各卡池的垫抽" :note="`${pools.length} 个卡池，可以设置保底规则`"><ul class="border-t"><li v-for="row in pools" :key="row.pool_id" class="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-8 gap-y-2 border-b py-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)_auto]">
        <div><p class="font-medium">{{ poolLabel(row.pool_id) }}</p><p class="text-muted-foreground text-[13px]">{{ row.total_records }} 条记录，其中{{ pullsText(row) }}，记录到 {{ ledgerDate(row.pity?.latest_record_at || row.pity?.as_of) }}</p></div>
        <div class="max-sm:order-last max-sm:col-span-2"><p class="flex flex-wrap items-baseline gap-x-5"><span>当前垫抽 <b class="text-xl font-semibold" :class="pityText(row.pity) === '未知' && 'text-muted-foreground'">{{ pityText(row.pity) }}</b></span><span class="text-muted-foreground text-[13px]">{{ row.pity?.hard_pity_remaining == null ? '距 S 保底未知' : `距你设的 S 保底最多 ${row.pity.hard_pity_remaining} 抽` }}</span></p><Meter v-if="pityGauge(row.pity)" class="mt-1.5" game="nte" :label="`${poolLabel(row.pool_id)}的垫抽`" :value="pityGauge(row.pity).value" :max="pityGauge(row.pity).max" />
          <details v-if="details(row).length" class="text-[13px]"><summary class="text-muted-foreground cursor-pointer max-md:py-3">怎么算的</summary><ul class="mt-1 list-disc pl-5"><li v-for="note in details(row)" :key="note">{{ note }}</li></ul></details></div>
        <div class="flex items-center justify-end gap-2 sm:w-36"><Badge v-if="row.pity?.rule_basis === 'user_configured'" variant="outline" class="max-sm:hidden">按你的规则</Badge><Button v-if="takesRule(row.pool_id)" size="sm" variant="ghost" :aria-label="`设置${poolLabel(row.pool_id)}的规则`" @click="rulePool = row.pool_id">规则</Button></div>
      </li></ul>
      <p class="text-muted-foreground mt-2 max-w-prose text-[13px] text-pretty">≥ 表示连续记录里还没有找到上一次 S，只能给出下限。记录不连续、有缺页或来自截图时，垫抽显示未知。</p></Fold>
      <PoolStats v-if="state.summary.analytics?.pools?.length" :data="state.summary.analytics" rarity="S 级" hint="可以在“逐抽账本”里导入更多记录来补全。" />
      <Fold title="逐抽记录" :note="state.total == null ? '' : `${state.total} 条`">
        <div class="mb-3"><Choice :model-value="state.pool" label="逐抽记录的卡池" :options="choices" @update:model-value="value => show(value)" /></div>
        <Notice v-if="state.recordsError" tone="error" class="mb-3">{{ state.recordsError }}<template #action><Button size="sm" variant="outline" @click="readRecords">重新读取</Button></template></Notice>
        <p v-if="!state.records.length" class="text-muted-foreground border-y py-6">{{ state.recordsLoading ? '正在读取记录' : state.recordsError ? '没有可以显示的记录。' : '这个卡池没有记录。' }}</p>
        <table v-else class="w-full"><caption class="sr-only">逐抽记录，新的在前</caption><thead class="text-muted-foreground text-left text-[13px]"><tr class="border-y"><th scope="col" class="py-1.5 font-normal">物品</th><th scope="col" class="w-14 text-right font-normal">品质</th><th scope="col" class="w-14 text-right font-normal">数量</th><th scope="col" class="w-40 pl-8 font-normal max-md:hidden">卡池</th><th scope="col" class="w-28 font-normal max-md:hidden">计数方式</th><th scope="col" class="w-44 text-right font-normal max-sm:hidden">时间</th></tr></thead>
          <tbody><tr v-for="row in whole ? state.records : state.records.slice(0, FIRST)" :key="row.uid" class="border-b"><th scope="row" class="py-1.5 pr-2 text-left font-normal"><span class="flex items-center gap-2.5"><Thumb v-if="picture(row)" :candidates="[picture(row)]" :name="row.reward_name" class="size-8" /><span class="min-w-0"><span class="block [overflow-wrap:anywhere]" :class="row.reward_rank === 'S' && 'font-semibold'">{{ row.reward_name || row.reward_id }}</span><span class="text-muted-foreground block text-xs md:hidden">{{ poolLabel(row.pool_group_id) }}，{{ resultLabel(row.result_type) }}<span class="block sm:hidden">{{ ledgerDate(row.timestamp) }}</span></span></span></span></th>
            <td class="text-right" :class="row.reward_rank === 'S' && 'font-semibold'">{{ row.reward_rank || '未知' }}</td><td class="text-right">{{ row.quantity ?? '未知' }}</td><td class="pl-8 max-md:hidden">{{ poolLabel(row.pool_group_id) }}</td><td class="max-md:hidden">{{ resultLabel(row.result_type) }}</td><td class="text-muted-foreground text-right max-sm:hidden">{{ ledgerDate(row.timestamp) }}</td></tr></tbody></table>
        <div class="mt-3 flex flex-wrap items-center gap-3"><Button v-if="!whole && state.records.length > FIRST" size="sm" variant="outline" @click="whole = true">再显示 {{ state.records.length - FIRST }} 条</Button>
        <nav v-if="pages > 1" aria-label="逐抽记录的页" class="ml-auto flex items-center gap-3"><Button size="sm" variant="outline" :disabled="current <= 1" @click="show(state.pool, state.offset - PAGE)">上一页</Button><span>{{ current }} / {{ pages }}</span><Button size="sm" variant="outline" :disabled="current >= pages" @click="show(state.pool, state.offset + PAGE)">下一页</Button></nav></div>
      </Fold>
    </div>
  </Block>
  <LedgerImport v-model:open="importing" @done="imported" />
  <LedgerExport v-model:open="exporting" :choices="choices" />
  <LedgerRule :pool="rulePool" :rules="state.rules" @close="rulePool = ''" @saved="ruled" />
</template>
