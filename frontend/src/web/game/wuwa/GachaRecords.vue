<script setup>
import { computed, ref, watch } from 'vue'
import { ClipboardPasteIcon, DownloadIcon, UploadIcon } from '@lucide/vue'
import { aggregateKind, gachaReason, gachaSource } from '../../../wuwa-gacha.js'
import { list, stamp, value } from '../../../wuwa-display.js'
import { gachaItemIcon } from '../../../wuwa-icons.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Block from '@/components/Block.vue'
import Fold from '@/tools/Fold.vue'
import PoolStats from '@/tools/PoolStats.vue'
import GachaDraws from './GachaDraws.vue'
import GachaPools from './GachaPools.vue'
import GameIcon from './GameIcon.vue'
import ShareBars from './ShareBars.vue'
import { PAGE, goldShare, hasNext, newestGold, poolList, poolNames, rarityRows, sourceTime } from './gacha.js'

/** What was imported, in short, and every record behind lines that open. `records` is the state of archive.js. */
const props = defineProps({ records: { type: Object, required: true }, accountKey: { type: String, required: true } })
defineEmits(['import', 'paste'])
const { archive, offset, busy, saving, load, save } = props.records
// A page holds 50 records; the latest ones are enough at first.
const FIRST = 10, whole = ref(false), gold = ref('')
watch([offset, gold], () => { whole.value = offset.value > 0 })
const rows = computed(() => list(gold.value ? archive.value.gold : archive.value.items)), shown = computed(() => whole.value ? rows.value : rows.value.slice(0, FIRST))
const names = computed(() => poolNames(archive.value)), coverage = computed(() => archive.value.coverage || {}), rarities = computed(() => rarityRows(archive.value.pools)), summaries = computed(() => archive.value.aggregates)
</script>
<template>
  <Block title="抽卡记录" note="只统计已导入的记录">
    <template #actions><div class="flex flex-wrap gap-2"><Button size="sm" variant="outline" title="点击后才读取剪贴板。先核对角色和区服，再给出预览，确认后才写入。" @click="$emit('paste')"><ClipboardPasteIcon data-icon="inline-start" />从剪贴板读取链接</Button><Button size="sm" variant="outline" @click="$emit('import')"><UploadIcon data-icon="inline-start" />导入记录</Button><Button size="sm" variant="outline" :disabled="saving" @click="save"><Spinner v-if="saving" data-icon="inline-start" /><DownloadIcon v-else data-icon="inline-start" />导出归档</Button></div></template>
    <div class="flex flex-wrap items-center gap-x-10 gap-y-3 pb-4">
      <dl class="flex shrink-0 gap-x-10"><div v-for="[label, number, unit] in [['已导入', archive.total, '抽'], ['五星', archive.gold_total, goldShare(archive) ? `占 ${goldShare(archive)}` : '']]" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="text-muted-foreground"><b class="num text-foreground text-[2rem] leading-none">{{ value(number) }}</b> {{ unit }}</dd></div></dl>
      <div class="text-muted-foreground min-w-64 flex-1 text-[13px]"><p v-if="!archive.total">还没有逐抽记录，只有第三方的五星汇总。</p><p v-else>记录从 {{ sourceTime(coverage.earliest) }} 到 {{ sourceTime(coverage.latest) }}，{{ coverage.complete ? '来源说明是完整历史' : '不代表完整历史' }}。最近一次导入是北京时间 {{ stamp(coverage.imported_at) }}，来自{{ gachaSource(coverage.source) }}。</p><p v-if="list(coverage.failed_pools).length" class="text-destructive">这些卡池没有完整读取：{{ poolList(coverage.failed_pools, names) }}。</p></div>
    </div>
    <div class="-mb-3 md:-mb-4">
      <Fold v-if="list(archive.pools).length" title="各卡池" :note="`${list(archive.pools).length} 个卡池的抽数、稀有度和垫抽`"><ShareBars v-if="rarities.length" class="mb-5 max-w-2xl" :rows="rarities" label="已导入记录的稀有度" shares /><GachaPools :archive="archive" :account-key="accountKey" @saved="load(offset)" /></Fold>
      <PoolStats v-if="archive.analytics" :data="archive.analytics" rarity="五星" hint="缺少的部分可以用“导入记录”补全。" />
      <Fold v-if="summaries?.total" title="第三方五星汇总" :note="`${summaries.total} 条，不计入逐抽统计`">
        <ul><li v-for="(item, index) in list(summaries.items)" :key="item.summary_id || index" class="flex items-start gap-3 border-b py-2.5"><GameIcon :src="gachaItemIcon(item)" :name="item.name || '垫'" /><div class="min-w-0 flex-1"><p class="flex flex-wrap items-baseline justify-between gap-x-3"><span class="font-medium">{{ item.name || '当前垫抽标记' }}</span><span>{{ aggregateKind(item) }} <b class="font-semibold">{{ value(item.period_count) }}</b> 抽</span></p><p class="text-muted-foreground text-[13px]">{{ names[item.pool] || `卡池 ${value(item.pool)}` }}，来自 {{ item.source }}，来源时间 {{ item.source_time }}（{{ item.time_basis === 'source_unix_timestamp' ? '来源的时间数值' : '来源显示的时间' }}）</p><p v-if="list(item.diagnostics).length" class="text-muted-foreground text-[13px]">{{ item.diagnostics.map(gachaReason).join('；') }}。</p></div></li></ul>
      </Fold>
      <Fold title="逐条记录" :note="`共 ${value(archive.total)} 条，五星 ${value(archive.gold_total)} 条`">
        <ToggleGroup type="single" :model-value="gold || 'all'" class="mb-3" aria-label="显示哪些记录" @update:model-value="key => key && (gold = key === 'all' ? '' : key)"><ToggleGroupItem value="all">全部</ToggleGroupItem><ToggleGroupItem value="gold">只看五星</ToggleGroupItem></ToggleGroup>
        <GachaDraws :rows="shown" :pool-names="names" :newest="gold ? newestGold({ ...archive, offset }) : undefined" :pictures="!!gold" :label="gold ? '五星记录' : '全部抽卡记录'" />
        <Button v-if="shown.length < rows.length" size="sm" variant="outline" class="mt-3" @click="whole = true">再显示 {{ rows.length - FIRST }} 条</Button>
        <nav v-else-if="offset || hasNext(archive, offset)" class="mt-3 flex flex-wrap items-center gap-3" aria-label="抽卡记录分页"><Button size="sm" variant="outline" :disabled="busy || offset === 0" @click="load(Math.max(0, offset - PAGE))">上一页</Button><span>第 {{ Math.floor(offset / PAGE) + 1 }} 页</span><Button size="sm" variant="outline" :disabled="busy || !hasNext(archive, offset)" @click="load(offset + PAGE)">下一页</Button><Spinner v-if="busy" /><span class="text-muted-foreground text-[13px]">五星记录和全部记录一起翻页，每页各 {{ PAGE }} 条。</span></nav>
        <p class="text-muted-foreground mt-3 max-w-prose text-[13px]">没有导入或超过官方保留期的抽卡不在其中。记录时间沿用来源的时区。</p>
      </Fold>
    </div>
  </Block>
</template>
