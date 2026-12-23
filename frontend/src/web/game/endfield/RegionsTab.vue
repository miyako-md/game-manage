<script setup>
import { collectionTotals } from '../../../endfield-reports.js'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import Ring from '@/components/Ring.vue'
import Artwork from './Artwork.vue'
import ProfileGate from './ProfileGate.vue'
import { areasOf, collectionKinds, couponOf, nameOf, officersText, pairOf, regionShare, rows, settlementCount, shown, wholePercent } from './profile.js'

const regionsOf = report => rows(report.regions?.items).map((region, index) => {
  const areas = areasOf(region), kinds = collectionKinds(areas), sums = new Map(collectionTotals(areas.map(area => area.items)).map(item => [item.key, item]))
  return { key: region.id || index, region, areas, kinds, share: regionShare(region), find: (area, key) => area.items.find(item => item.key === key), sum: key => sums.get(key),
    voucher: { current: region.money?.current ?? region.money?.count ?? null, total: region.money?.total ?? null }, settlements: rows(region.settlements) }
})
// A sum that leaves an area out would read as the whole region, so it stays unknown.
const whole = item => item && !item.partial && item.current != null ? item : null
const sumText = item => whole(item) ? pairOf(item) : '未知'
const finished = item => item?.remaining === 0
const percentText = percent => percent == null ? '—' : `${percent}%`
</script>
<template>
  <ProfileGate v-slot="{ report, outdated }" shows="各地区的调度券、据点和区域收集进度">
    <Block v-if="!regionsOf(report).length" title="地区建设"><p class="text-muted-foreground">还没有地区建设资料。</p></Block>
    <Block v-for="entry in regionsOf(report)" :key="entry.key" :title="nameOf(entry.region)" plain :note="[`等级 ${shown(entry.region.level)}`, entry.share.percent != null && `收集了 ${entry.share.least ? '≥' : ''}${entry.share.percent}%`].filter(Boolean).join('，')">
      <div class="grid gap-3.5 md:gap-[18px]">
        <ul class="panel flex flex-wrap items-center gap-x-8 gap-y-5 px-4 py-4 md:px-5" :aria-label="`${nameOf(entry.region)}的合计`">
          <li class="flex items-center gap-4 max-sm:w-full sm:border-r sm:pr-8"><Ring :value="entry.voucher.current" :max="entry.voucher.total" :size="82" :stroke="6" label="地区调度券" :muted="outdated"><span class="num text-lg" aria-hidden="true">{{ percentText(wholePercent(entry.voucher.current, entry.voucher.total)) }}</span></Ring><p><span class="text-muted-foreground block text-[13px]">地区调度券</span><b class="num text-3xl leading-9">{{ entry.voucher.current ?? '未知' }}</b><span class="text-muted-foreground"> / {{ entry.voucher.total ?? '未知' }}</span></p></li>
          <li v-for="kind in entry.kinds" :key="kind.key" class="flex items-center gap-3"><Ring :value="whole(entry.sum(kind.key))?.current" :max="whole(entry.sum(kind.key))?.total" :size="52" :label="`${kind.label}合计`" :muted="outdated"><span class="num text-[13px]" aria-hidden="true">{{ percentText(whole(entry.sum(kind.key))?.percent) }}</span></Ring><p><span class="text-muted-foreground block text-[13px]">{{ kind.label }}</span><span :class="whole(entry.sum(kind.key)) ? 'font-semibold' : 'text-muted-foreground'">{{ sumText(entry.sum(kind.key)) }}</span></p></li>
        </ul>
        <section class="min-w-0"><h3 class="mb-2 font-semibold">据点 <span class="text-muted-foreground font-normal">{{ settlementCount(entry.region) == null ? '数量未知' : `${settlementCount(entry.region)} 个` }}</span></h3>
          <ul v-if="entry.settlements.length" class="grid gap-3.5 sm:grid-cols-2 md:gap-[18px] lg:grid-cols-3"><li v-for="(settlement, index) in entry.settlements" :key="settlement.id || index" class="panel px-4 py-3.5 md:px-5">
            <p class="flex items-baseline justify-between gap-3"><span class="font-semibold [overflow-wrap:anywhere]">{{ settlement.name || '未命名据点' }}</span><span class="text-muted-foreground shrink-0 text-[13px]">等级 {{ shown(settlement.level) }}</span></p>
            <p class="mt-2.5 mb-1 flex justify-between gap-2 text-[13px]"><span class="text-muted-foreground">基地调度券</span>{{ pairOf(couponOf(settlement)) }}</p><Meter :value="couponOf(settlement).current" :max="couponOf(settlement).total" game="endfield" :label="`${settlement.name || '据点'}的基地调度券`" :class="outdated && 'opacity-45'" />
            <div class="mt-3 flex min-h-9 items-center gap-2"><span v-if="rows(settlement.officers).length" class="flex gap-1"><Artwork v-for="(officer, number) in rows(settlement.officers)" :key="officer.id || number" :operator="officer" class="size-9" /></span><p class="min-w-0 text-[13px] [overflow-wrap:anywhere]"><span class="text-muted-foreground">派驻：</span>{{ officersText(settlement) }}</p></div>
          </li></ul>
          <p v-else class="panel text-muted-foreground px-4 py-3.5">{{ settlementCount(entry.region) === 0 ? '还没有据点。' : '来源没有提供据点资料。' }}</p>
        </section>
        <section v-if="entry.areas.length && entry.kinds.length" class="min-w-0"><h3 class="mb-2 font-semibold">区域收集</h3>
          <div class="panel px-4 py-1.5 max-md:hidden md:px-5"><table class="w-full"><caption class="sr-only">{{ nameOf(entry.region) }}各区域的收集进度</caption><thead class="text-muted-foreground text-[13px]"><tr><th scope="col" class="py-2 text-left font-normal">区域</th><th v-for="kind in entry.kinds" :key="kind.key" scope="col" class="py-2 pl-6 text-left font-normal">{{ kind.label }}</th></tr></thead>
            <tbody><tr v-for="area in entry.areas" :key="area.key" class="border-t"><th scope="row" class="py-2.5 text-left font-semibold">{{ area.name }}</th><td v-for="kind in entry.kinds" :key="kind.key" class="w-[16%] py-2.5 pl-6"><template v-if="entry.find(area, kind.key)"><span :class="entry.find(area, kind.key).current == null && 'text-muted-foreground'">{{ pairOf(entry.find(area, kind.key)) }}</span><span v-if="entry.find(area, kind.key).remaining != null" class="ml-2 text-[13px]" :class="finished(entry.find(area, kind.key)) && !outdated ? 'text-ok font-medium' : 'text-muted-foreground'">{{ finished(entry.find(area, kind.key)) ? '收齐' : `剩 ${entry.find(area, kind.key).remaining}` }}</span></template><span v-else class="text-muted-foreground">未提供</span></td></tr></tbody></table></div>
          <div class="grid gap-3.5 md:hidden"><section v-for="area in entry.areas" :key="area.key" class="panel px-4 py-3.5"><h4 class="font-semibold">{{ area.name }}</h4><dl class="mt-1.5 grid gap-1.5"><div v-for="item in area.items" :key="item.key" class="flex justify-between gap-3 text-[13px]"><dt class="text-muted-foreground">{{ item.label }}</dt><dd>{{ pairOf(item) }}<span v-if="item.remaining != null" :class="finished(item) && !outdated ? 'text-ok' : 'text-muted-foreground'">{{ finished(item) ? '，收齐' : `，剩 ${item.remaining}` }}</span></dd></div></dl></section></div>
          <p v-if="entry.kinds.some(kind => !whole(entry.sum(kind.key)))" class="text-muted-foreground mt-2 text-[13px]">有区域没有提供数量时，合计显示为未知。</p>
        </section>
      </div>
    </Block>
  </ProfileGate>
</template>
