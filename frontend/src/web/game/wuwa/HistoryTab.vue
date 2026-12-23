<script setup>
import { computed, ref, watch } from 'vue'
import { ChevronRightIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { count, stamp } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Notice from '@/components/Notice.vue'
import Numbers from '../progress/Numbers.vue'
import HistorySheet from './HistorySheet.vue'
import ShareBars from './ShareBars.vue'
import { useWuwa } from './data.js'
import { KINDS, PAGE, growthFacts, historyRows, seasonRows } from './history.js'

/** The archive of what was read before. It starts with the first reading; nothing older is reconstructed. */
const { snaps, accountKey, roleNames, now } = useWuwa()
const kind = ref('tower'), archive = ref(null), offset = ref(0), busy = ref(false), error = ref(''), towers = ref(null), opened = ref(null), filling = ref(false)
const request = useWuwaRequest(() => accountKey.value, () => { archive.value = towers.value = opened.value = null; offset.value = 0; busy.value = filling.value = false; error.value = '' })
async function load(page = 0) {
  busy.value = true; error.value = ''
  try {
    const answer = await request.run(`history?kind=${kind.value}&limit=${PAGE}&offset=${page}`)
    if (!answer) return
    archive.value = answer; offset.value = page; busy.value = false
    if (kind.value === 'tower' && !page) towers.value = answer
  } catch (failure) { error.value = failure.message; busy.value = false }
}
function change(next) { if (!next || next === kind.value) return; request.cancel(); kind.value = next; archive.value = null; load() }
async function backfill() {
  busy.value = filling.value = true; error.value = ''
  try {
    const answer = await request.run('history/backfill', {})
    if (!answer) return
    toast.success(`新增 ${count(answer.inserted)} 条记录`, { description: answer.message })
    await load(0)
  } catch (failure) { error.value = failure.message; busy.value = false } finally { filling.value = false }
}
watch(accountKey, key => { if (key) load() }, { immediate: true })
const rows = computed(() => historyRows(archive.value?.items, { kind: kind.value, names: roleNames.value })), seasons = computed(() => kind.value === 'tower' ? seasonRows(archive.value?.items) : [])
const facts = computed(() => growthFacts({ combat: snaps.value.combat?.payload, archive: towers.value }))
</script>
<template>
  <DataState v-if="!accountKey" :snapshot="snaps.account" name="账号档案" :empty="!snaps.account?.reading || undefined" empty-text="账号档案没有写明角色和区服，无法读取成长记录" :now="now" />
  <Block v-else title="成长记录" plain>
    <template #actions><div class="flex flex-wrap items-center gap-2"><ToggleGroup :model-value="kind" type="single" aria-label="记录的类型" @update:model-value="change"><ToggleGroupItem v-for="[id, label] in KINDS" :key="id" :value="id" class="max-[359px]:px-2">{{ label }}</ToggleGroupItem></ToggleGroup><Button variant="outline" :disabled="busy" @click="backfill"><Spinner v-if="filling" data-icon="inline-start" />补记现有数据</Button></div></template>
    <div class="panel px-4 py-4 md:px-5"><Numbers :rows="facts" /><p class="text-muted-foreground mt-3 text-[13px]">同步后自动保存变化，打开过角色详情才有完整面板的记录。“补记现有数据”把已同步的数据存进来，更早的成绩不会推测。</p></div>
    <Notice v-if="error" tone="error" class="mt-3" :title="archive ? '操作没有完成' : '成长记录读取失败'">{{ error }}<template #action><Button size="sm" variant="outline" :disabled="busy" @click="load(offset)">重新读取</Button></template></Notice>
    <p v-if="busy && !archive" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取记录</p>
    <template v-if="archive">
      <section v-if="seasons.length" class="panel mt-3.5 px-4 py-4 md:mt-[18px] md:px-5" aria-label="每期深境区星数"><h3 class="font-semibold">每期深境区星数</h3><ShareBars class="mt-1.5" :rows="seasons" label="每期深境区星数" unit=" 星" /></section>
      <h3 class="title mt-7 pb-2.5 text-lg">{{ KINDS.find(([id]) => id === kind)[1] }}<span class="text-muted-foreground ml-2 font-sans text-[13px] font-normal tracking-normal">共 {{ count(archive.total) }} 条{{ archive.archive_started_at ? `，从 ${stamp(archive.archive_started_at)} 开始记录` : '' }}</span></h3>
      <p v-if="!rows.length" class="panel text-muted-foreground px-4 py-5">还没有这类记录。同步一次，或点“补记现有数据”。</p>
      <ul v-else class="panel overflow-hidden"><li v-for="row in rows" :key="row.item.id" class="border-t first:border-t-0"><button type="button" class="hover:bg-muted/60 focus-visible:ring-ring/50 grid min-h-14 w-full grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 px-4 py-2.5 text-left md:px-5 outline-none focus-visible:ring-3 focus-visible:ring-inset sm:grid-cols-[minmax(0,17rem)_minmax(0,1fr)_auto]" @click="opened = row"><span><span class="block font-medium">{{ row.title }}</span><span class="text-muted-foreground text-[13px]">记录于 {{ stamp(row.item.observed_at) }}</span></span><span class="min-w-0 max-sm:order-last max-sm:col-span-2" :class="row.first && 'text-muted-foreground'"><template v-if="row.stars?.got != null">深境区 {{ row.stars.got }}{{ row.stars.cap == null ? '' : ` / ${row.stars.cap}` }} 星，</template>{{ row.summary }}</span><ChevronRightIcon class="text-muted-foreground size-4" aria-hidden="true" /></button></li></ul>
      <nav v-if="offset || archive.total > PAGE" class="mt-3 flex items-center gap-3" aria-label="成长记录分页"><Button size="sm" variant="outline" :disabled="busy || offset === 0" @click="load(Math.max(0, offset - PAGE))">上一页</Button><span>第 {{ Math.floor(offset / PAGE) + 1 }} 页</span><Button size="sm" variant="outline" :disabled="busy || offset + PAGE >= archive.total" @click="load(offset + PAGE)">下一页</Button><Spinner v-if="busy" /></nav>
    </template>
    <HistorySheet :row="opened" :kind="kind" :names="roleNames" :scope-key="accountKey" @close="opened = null" />
  </Block>
</template>
