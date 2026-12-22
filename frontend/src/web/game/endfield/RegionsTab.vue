<script setup>
import { collectionTotals } from '../../../endfield-reports.js'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import Artwork from './Artwork.vue'
import ProfileGate from './ProfileGate.vue'
import { areasOf, collectionKinds, couponOf, nameOf, officersText, pairOf, rows, settlementCount, shown } from './profile.js'

const regionsOf = report => rows(report.regions?.items).map((region, index) => {
  const areas = areasOf(region), kinds = collectionKinds(areas), sums = new Map(collectionTotals(areas.map(area => area.items)).map(item => [item.key, item]))
  return { key: region.id || index, region, areas, kinds, find: (area, key) => area.items.find(item => item.key === key), sum: key => sums.get(key),
    voucher: { current: region.money?.current ?? region.money?.count ?? null, total: region.money?.total ?? null }, settlements: rows(region.settlements) }
})
// A sum that leaves an area out would read as the whole region, so it stays unknown.
const sumText = item => !item || item.partial || item.current == null ? '未知' : pairOf(item)
const finished = item => item?.remaining === 0
</script>
<template>
  <ProfileGate v-slot="{ report, outdated }" shows="各地区的调度券、据点和区域收集进度">
    <Block v-if="!regionsOf(report).length" title="地区建设"><p class="text-muted-foreground">还没有地区建设资料。</p></Block>
    <Block v-for="entry in regionsOf(report)" :key="entry.key" :title="nameOf(entry.region)" :note="`等级 ${shown(entry.region.level)}`">
      <div class="grid gap-x-10 gap-y-5 lg:grid-cols-[18rem_minmax(0,1fr)]">
        <div><p class="text-muted-foreground">地区调度券</p><p><b class="text-4xl font-semibold">{{ entry.voucher.current ?? '未知' }}</b><span class="text-muted-foreground"> / {{ entry.voucher.total ?? '未知' }}</span></p><Meter class="mt-2" :value="entry.voucher.current" :max="entry.voucher.total" game="endfield" label="地区调度券" :class="outdated && 'opacity-45'" /></div>
        <div class="min-w-0"><h3 class="border-b pb-1.5 font-medium">据点 <span class="text-muted-foreground font-normal">{{ settlementCount(entry.region) == null ? '数量未知' : `${settlementCount(entry.region)} 个` }}</span></h3>
          <ul><li v-for="(settlement, index) in entry.settlements" :key="settlement.id || index" class="grid gap-x-6 gap-y-1 border-b py-2.5 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_minmax(0,1.2fr)] sm:items-center">
            <p class="font-medium [overflow-wrap:anywhere]">{{ settlement.name || '未命名据点' }}<span class="text-muted-foreground font-normal"> 等级 {{ shown(settlement.level) }}</span></p>
            <div><p class="flex justify-between gap-2 text-[13px]"><span class="text-muted-foreground">基地调度券</span>{{ pairOf(couponOf(settlement)) }}</p><Meter class="mt-1" :value="couponOf(settlement).current" :max="couponOf(settlement).total" game="endfield" :label="`${settlement.name || '据点'}的基地调度券`" :class="outdated && 'opacity-45'" /></div>
            <div class="flex items-center gap-2"><span v-if="rows(settlement.officers).length" class="flex gap-1"><Artwork v-for="(officer, number) in rows(settlement.officers)" :key="officer.id || number" :operator="officer" class="size-8" /></span><p class="min-w-0 text-[13px] [overflow-wrap:anywhere]"><span class="text-muted-foreground">派驻：</span>{{ officersText(settlement) }}</p></div>
          </li></ul>
          <p v-if="!entry.settlements.length" class="text-muted-foreground py-2.5">{{ settlementCount(entry.region) === 0 ? '还没有据点。' : '来源没有提供据点资料。' }}</p>
        </div>
      </div>
      <template v-if="entry.areas.length && entry.kinds.length">
        <h3 class="mt-6 border-b pb-1.5 font-medium">区域收集</h3>
        <table class="w-full max-md:hidden"><caption class="sr-only">{{ nameOf(entry.region) }}各区域的收集进度</caption><thead class="text-muted-foreground text-[13px]"><tr class="border-b"><th scope="col" class="py-1.5 text-left font-normal">区域</th><th v-for="kind in entry.kinds" :key="kind.key" scope="col" class="py-1.5 pl-6 text-left font-normal">{{ kind.label }}</th></tr></thead>
          <tbody><tr v-for="area in entry.areas" :key="area.key" class="border-b"><th scope="row" class="py-2 text-left font-medium">{{ area.name }}</th><td v-for="kind in entry.kinds" :key="kind.key" class="w-[15%] py-2 pl-6 align-top"><template v-if="entry.find(area, kind.key)"><p class="flex justify-between gap-2"><span>{{ pairOf(entry.find(area, kind.key)) }}</span><span v-if="entry.find(area, kind.key).remaining != null" class="text-[13px]" :class="finished(entry.find(area, kind.key)) && !outdated ? 'text-ok' : 'text-muted-foreground'">{{ finished(entry.find(area, kind.key)) ? '收齐' : `剩 ${entry.find(area, kind.key).remaining}` }}</span></p><Meter class="mt-1" :value="entry.find(area, kind.key).current" :max="entry.find(area, kind.key).total" game="endfield" :label="`${area.name}的${kind.label}`" /></template><span v-else class="text-muted-foreground">未提供</span></td></tr></tbody>
          <tfoot v-if="entry.areas.length > 1"><tr><th scope="row" class="text-muted-foreground py-2 text-left font-normal">合计</th><td v-for="kind in entry.kinds" :key="kind.key" class="py-2 pl-6 font-semibold">{{ sumText(entry.sum(kind.key)) }}</td></tr></tfoot>
        </table>
        <div class="md:hidden"><section v-for="area in entry.areas" :key="area.key" class="border-b py-2.5"><h4 class="font-medium">{{ area.name }}</h4><dl class="mt-1 grid gap-y-1.5"><div v-for="item in area.items" :key="item.key" class="grid grid-cols-[minmax(0,1fr)_5rem_auto] items-center gap-x-3 text-[13px]"><dt class="text-muted-foreground">{{ item.label }}</dt><dd><Meter :value="item.current" :max="item.total" game="endfield" :label="`${area.name}的${item.label}`" /></dd><dd class="min-w-24 text-right">{{ pairOf(item) }}{{ item.remaining == null ? '' : finished(item) ? '，收齐' : `，剩 ${item.remaining}` }}</dd></div></dl></section>
          <dl v-if="entry.areas.length > 1" class="flex flex-wrap gap-x-5 gap-y-1 py-2.5 text-[13px]"><div v-for="kind in entry.kinds" :key="kind.key" class="flex gap-1.5"><dt class="text-muted-foreground">{{ kind.label }}合计</dt><dd class="font-semibold">{{ sumText(entry.sum(kind.key)) }}</dd></div></dl></div>
        <p v-if="entry.areas.length > 1" class="text-muted-foreground mt-2 text-[13px]">有区域没有提供数量时，合计显示为未知。</p>
      </template>
    </Block>
  </ProfileGate>
</template>
