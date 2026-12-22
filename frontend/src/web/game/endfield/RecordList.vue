<script setup>
import { computed, ref, watch } from 'vue'
import { getRecords, pullDate, rarityLabel } from '../../../endfield-gacha-api.js'
import { gachaArtwork } from '../../../endfield-reports.js'
import { isGachaGift } from '../../../endfield-gacha-summary.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Artwork from './Artwork.vue'
import { isUnverified, recordKind, recordTag, useGacha } from './gacha.js'
import { rows } from './profile.js'
import { useRequest } from './requests.js'

/** The single draws, read page by page from the server once the list is opened. It follows the category chosen above. */
const props = defineProps({ category: { type: String, default: '' } })
const PAGE = 50, ALL = 'all'
const { pools } = useGacha(), opened = ref(false), pool = ref(ALL), offset = ref(0)
const { data, busy, error, load, reset } = useRequest((signal, key, start) => key === 'weapon' ? getRecords('', start, PAGE, 'weapon') : getRecords(key === ALL ? '' : key, start, PAGE), { words: message => message })
const options = computed(() => [[ALL, '全部卡池'], ...(pools.value.some(row => row.kind === 'weapon') ? [['weapon', '武器申领（全部）']] : []), ...pools.value.map(row => [row.key, row.label])])
watch(() => props.category, key => { pool.value = options.value.some(([value]) => value === key) ? key : ALL })
watch(options, list => { if (!list.some(([value]) => value === pool.value)) pool.value = ALL })
// Private rows are dropped when the list closes or its filter changes, also those still on their way.
watch([opened, pool], () => { reset(); offset.value = 0; if (opened.value) turn(0) })
// The position moves with the rows, so a page that failed keeps the older one and its numbers.
let wanted = 0
async function turn(start) { wanted = start; if (await load(pool.value, start)) offset.value = start }
const records = computed(() => rows(data.value?.records)), total = computed(() => data.value?.total || 0)
const top = row => row.rarity === 6 && !isGachaGift(row) && !isUnverified(row)
</script>
<template>
  <details class="border-foreground border-t-2 pt-3" @toggle="opened = $event.target.open"><summary class="cursor-pointer text-base font-semibold">逐条记录<span class="text-muted-foreground ml-2 text-[13px] font-normal">北京时间</span></summary>
    <div class="flex flex-wrap items-center gap-2 py-3">
      <Select v-model="pool"><SelectTrigger aria-label="逐条记录的卡池"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="[value, label] in options" :key="value" :value="value">{{ label }}</SelectItem></SelectGroup></SelectContent></Select>
      <span class="text-muted-foreground" role="status">{{ busy ? '正在读取' : total ? `第 ${offset + 1} 至 ${Math.min(offset + PAGE, total)} 条，共 ${total} 条` : '' }}</span>
      <Button size="sm" variant="outline" class="ml-auto" :disabled="busy || offset === 0" @click="turn(Math.max(0, offset - PAGE))">上一页</Button><Button size="sm" variant="outline" :disabled="busy || offset + PAGE >= total" @click="turn(offset + PAGE)">下一页</Button>
    </div>
    <p v-if="error" role="alert" class="text-destructive border-t py-3">{{ error }}<Button size="sm" variant="outline" class="ml-3" @click="turn(wanted)">重试</Button></p>
    <table v-if="records.length" class="w-full" :class="busy && 'opacity-60'"><caption class="sr-only">抽卡逐条记录</caption><thead class="text-muted-foreground text-left text-[13px]"><tr class="border-y"><th scope="col" class="py-1.5 font-normal">名称</th><th scope="col" class="px-2 py-1.5 font-normal">稀有度</th><th scope="col" class="px-2 py-1.5 font-normal max-sm:hidden">卡池</th><th scope="col" class="px-2 py-1.5 font-normal max-sm:hidden">时间</th></tr></thead>
      <tbody><tr v-for="row in records" :key="`${row.pool_key}-${row.seq_id}`" class="border-b"><th scope="row" class="py-1.5 pr-2 text-left font-normal"><div class="flex items-center gap-2.5"><Artwork :src="gachaArtwork(row, recordKind(row))" :name="row.name || '未知'" class="size-8" /><div class="min-w-0"><p class="flex flex-wrap items-center gap-x-2 [overflow-wrap:anywhere]" :class="top(row) && 'font-semibold'">{{ row.name || '未知' }}<Badge v-if="recordTag(row)" variant="outline">{{ recordTag(row) }}</Badge></p><p class="text-muted-foreground text-xs sm:hidden">{{ row.pool_name || '卡池未提供' }}，{{ pullDate(row.gacha_ts) }}</p></div></div></th><td class="px-2 whitespace-nowrap" :class="top(row) && 'font-semibold'">{{ rarityLabel(row.rarity) }}</td><td class="px-2 max-sm:hidden">{{ row.pool_name || '未提供' }}</td><td class="px-2 whitespace-nowrap max-sm:hidden">{{ pullDate(row.gacha_ts) }}</td></tr></tbody>
    </table>
    <p v-else-if="!busy && !error" class="text-muted-foreground border-t py-3">没有记录。</p>
    <p v-if="records.some(isGachaGift)" class="text-muted-foreground mt-2 text-[13px]">额外奖励不计入抽数、出货和垫抽。</p>
  </details>
</template>
