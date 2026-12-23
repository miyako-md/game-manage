<script setup>
import { computed, onMounted, ref } from 'vue'
import { ClipboardPasteIcon, DownloadIcon, UploadIcon } from '@lucide/vue'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { aggregateKind, gachaReason, gachaSource } from '../../../wuwa-gacha.js'
import { list, stamp, value } from '../../../wuwa-display.js'
import { gachaItemIcon } from '../../../wuwa-icons.js'
import { Button } from '@/components/ui/button'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyTitle } from '@/components/ui/empty'
import { Spinner } from '@/components/ui/spinner'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import PoolStats from '@/tools/PoolStats.vue'
import GachaDraws from './GachaDraws.vue'
import GachaImport from './GachaImport.vue'
import GachaPools from './GachaPools.vue'
import GameIcon from './GameIcon.vue'
import ShareBars from './ShareBars.vue'
import { PAGE, goldShare, hasNext, newestGold, poolList, poolNames, rarityRows, sourceTime } from './gacha.js'

/** The archive of imported pulls. Reading it never contacts the game; new records come in through GachaImport.vue. */
const props = defineProps({ accountKey: { type: String, required: true } })
const archive = ref(null), offset = ref(0), busy = ref(false), error = ref(''), outcome = ref(null), importing = ref(false), importer = ref(null), saving = ref(false)
const request = useWuwaRequest(() => props.accountKey), exporter = useWuwaRequest(() => props.accountKey)
async function load(page = 0) {
  busy.value = true; error.value = ''
  try {
    const answer = await request.run(`gacha?limit=${PAGE}&offset=${page}`)
    if (!answer) return
    archive.value = answer; offset.value = page; busy.value = false
  } catch (failure) { error.value = failure.message; busy.value = false }
}
onMounted(() => load())
function imported(result) { outcome.value = result; importing.value = false; load(0) }
function paste() { outcome.value = null; importing.value = true; importer.value.paste() }
/** Large archives come in parts; each one is a file that can be imported again on its own. */
async function save() {
  saving.value = true; error.value = ''
  try {
    for (let next = 0; next != null;) {
      const part = await exporter.run(`gacha/export?limit=2000&offset=${next}`)
      if (!part) return
      const link = document.createElement('a'), url = URL.createObjectURL(new Blob([JSON.stringify(part)], { type: 'application/json' }))
      link.href = url; link.download = `wuwa-gacha-${next}.json`; link.click(); URL.revokeObjectURL(url)
      next = part.export_page?.next_offset ?? null
    }
  } catch (failure) { error.value = failure.message } finally { saving.value = false }
}
const names = computed(() => poolNames(archive.value)), empty = computed(() => archive.value?.state === 'need_import' || (!archive.value?.total && !archive.value?.aggregates?.total))
const coverage = computed(() => archive.value?.coverage || {}), rarities = computed(() => rarityRows(archive.value?.pools)), summaries = computed(() => archive.value?.aggregates)
</script>
<template>
  <Block title="抽卡记录" note="只统计已导入的记录">
    <template #actions><div class="flex flex-wrap gap-2"><Button size="sm" variant="outline" title="点击后才读取剪贴板。先核对角色和区服，再给出预览，确认后才写入。" @click="paste"><ClipboardPasteIcon data-icon="inline-start" />从剪贴板读取链接</Button><Button size="sm" variant="outline" @click="importing = true"><UploadIcon data-icon="inline-start" />导入记录</Button><Button size="sm" variant="outline" :disabled="saving || !archive || empty" @click="save"><Spinner v-if="saving" data-icon="inline-start" /><DownloadIcon v-else data-icon="inline-start" />导出归档</Button></div></template>
    <Notice v-if="error" tone="error" class="mb-3" :title="archive ? '操作没有完成' : '抽卡记录读取失败'">{{ error }}<template #action><Button size="sm" variant="outline" :disabled="busy" @click="load(offset)">重新读取</Button></template></Notice>
    <Notice v-if="outcome" class="mb-3" :title="outcome.state === 'need_import' ? '这次没有得到记录，已有的档案不变' : `收到 ${value(outcome.received)} 条，新增 ${value(outcome.inserted)} 条`"><template v-if="list(outcome.failed_pools).length">部分卡池没有读到：{{ poolList(outcome.failed_pools, names) }}。只保存了成功的部分。</template><template #action><Button size="sm" variant="ghost" @click="outcome = null">知道了</Button></template></Notice>
    <p v-if="busy && !archive" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取抽卡记录</p>
    <Empty v-if="archive && empty" class="border"><EmptyHeader><EmptyTitle>还没有抽卡记录</EmptyTitle><EmptyDescription>用游戏里的官方链接、导出的文件或截图导入。写入之前都会先给出预览。</EmptyDescription></EmptyHeader><EmptyContent><Button @click="importing = true">导入记录</Button></EmptyContent></Empty>
    <template v-else-if="archive">
      <div class="grid items-start gap-x-10 gap-y-4 border-b pb-4 sm:grid-cols-[auto_minmax(0,1fr)]">
        <dl class="flex flex-wrap gap-x-8 gap-y-3"><div><dt class="text-muted-foreground text-[13px]">已导入</dt><dd><b class="text-4xl font-semibold">{{ value(archive.total) }}</b> 抽</dd></div><div><dt class="text-muted-foreground text-[13px]">五星</dt><dd><b class="text-4xl font-semibold">{{ value(archive.gold_total) }}</b><span v-if="goldShare(archive)" class="text-muted-foreground"> 占 {{ goldShare(archive) }}</span></dd></div></dl>
        <ShareBars v-if="rarities.length" class="max-w-xl" :rows="rarities" label="已导入记录的稀有度" shares />
      </div>
      <p class="text-muted-foreground mt-3 max-w-prose text-[13px]">记录从 {{ sourceTime(coverage.earliest) }} 到 {{ sourceTime(coverage.latest) }}，{{ coverage.complete ? '来源说明是完整历史' : '不代表完整历史' }}。没有导入或超过官方保留期的抽卡不在其中。记录时间沿用来源的时区。最近一次导入是北京时间 {{ stamp(coverage.imported_at) }}，来自{{ gachaSource(coverage.source) }}。</p>
      <p v-if="list(coverage.failed_pools).length" class="text-destructive mt-1 text-[13px]">这些卡池没有完整读取：{{ poolList(coverage.failed_pools, names) }}。</p>
    </template>
  </Block>
  <template v-if="archive && !empty">
    <GachaPools v-if="list(archive.pools).length" :archive="archive" :account-key="accountKey" @saved="load(offset)" />
    <PoolStats v-if="archive.analytics" game="wuthering_waves" :data="archive.analytics" rarity="五星" hint="缺少的部分可以用“导入记录”补全。" />
    <Block v-if="summaries?.total" title="第三方五星汇总" :note="`${summaries.total} 条，不计入逐抽统计`">
      <ul><li v-for="(item, index) in list(summaries.items)" :key="item.summary_id || index" class="flex items-start gap-3 border-b py-2.5"><GameIcon :src="gachaItemIcon(item)" :name="item.name || '垫'" /><div class="min-w-0 flex-1"><p class="flex flex-wrap items-baseline justify-between gap-x-3"><span class="font-medium">{{ item.name || '当前垫抽标记' }}</span><span>{{ aggregateKind(item) }} <b class="font-semibold">{{ value(item.period_count) }}</b> 抽</span></p><p class="text-muted-foreground text-[13px]">{{ names[item.pool] || `卡池 ${value(item.pool)}` }}，来自 {{ item.source }}，来源时间 {{ item.source_time }}（{{ item.time_basis === 'source_unix_timestamp' ? '来源的时间数值' : '来源显示的时间' }}）</p><p v-if="list(item.diagnostics).length" class="text-muted-foreground text-[13px]">{{ item.diagnostics.map(gachaReason).join('；') }}。</p></div></li></ul>
    </Block>
    <Block title="五星记录" :note="`共 ${value(archive.gold_total)} 条`"><GachaDraws :rows="list(archive.gold)" :pool-names="names" :newest="newestGold({ ...archive, offset })" pictures label="五星记录" /></Block>
    <Block title="全部记录" :note="`共 ${value(archive.total)} 条`">
      <GachaDraws :rows="list(archive.items)" :pool-names="names" label="全部抽卡记录" />
      <nav class="mt-3 flex flex-wrap items-center gap-3" aria-label="抽卡记录分页"><Button size="sm" variant="outline" :disabled="busy || offset === 0" @click="load(Math.max(0, offset - PAGE))">上一页</Button><span>第 {{ Math.floor(offset / PAGE) + 1 }} 页</span><Button size="sm" variant="outline" :disabled="busy || !hasNext(archive, offset)" @click="load(offset + PAGE)">下一页</Button><Spinner v-if="busy" /><span class="text-muted-foreground text-[13px]">五星记录和全部记录一起翻页，每页各 {{ PAGE }} 条。</span></nav>
    </Block>
  </template>
  <GachaImport ref="importer" v-model:open="importing" :account-key="accountKey" @imported="imported" />
</template>
