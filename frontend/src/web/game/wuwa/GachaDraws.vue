<script setup>
import { value } from '../../../wuwa-display.js'
import { gachaItemIcon } from '../../../wuwa-icons.js'
import { Badge } from '@/components/ui/badge'
import GameIcon from './GameIcon.vue'
import { sourceTime } from './gacha.js'
/** One page of pulls. `newest` marks the latest five-star of the whole archive. */
defineProps({ rows: { type: Array, required: true }, poolNames: { type: Object, required: true }, label: { type: String, required: true }, newest: Object, pictures: Boolean })
</script>
<template>
  <p v-if="!rows.length" class="text-muted-foreground border-b py-4">这一页没有记录。</p>
  <table v-else class="w-full text-left"><caption class="sr-only">{{ label }}</caption>
    <thead class="text-muted-foreground text-[13px]"><tr class="border-b"><th scope="col" class="py-2 font-normal">获得</th><th scope="col" class="hidden font-normal sm:table-cell">卡池</th><th scope="col" class="hidden font-normal sm:table-cell">时间</th><th scope="col" class="w-14 text-right font-normal">星级</th><th scope="col" class="w-14 text-right font-normal">数量</th></tr></thead>
    <tbody><tr v-for="(row, index) in rows" :key="row.draw_id || index" class="border-b">
      <th scope="row" class="py-2 pr-2 font-normal"><div class="flex items-center gap-3"><GameIcon v-if="pictures" :src="gachaItemIcon(row)" :name="row.name || '五'" /><div class="min-w-0"><p class="[overflow-wrap:anywhere]" :class="['4', '5'].includes(String(row.rarity)) && 'font-medium'">{{ row.name || '名称未知' }}<Badge v-if="newest && row === newest" variant="secondary" class="ml-2">最近一次</Badge></p><p class="text-muted-foreground text-[13px]">{{ row.resource_type }}<span class="sm:hidden">{{ row.resource_type ? '，' : '' }}{{ poolNames[row.pool] || value(row.pool) }}，{{ sourceTime(row.time) }}</span></p></div></div></th>
      <td class="hidden sm:table-cell">{{ poolNames[row.pool] || value(row.pool) }}</td><td class="hidden sm:table-cell">{{ sourceTime(row.time) }}</td>
      <td class="text-right" :class="String(row.rarity) === '5' && 'font-semibold text-(--line)'">{{ value(row.rarity) }}</td><td class="text-right">{{ value(row.count) }}</td>
    </tr></tbody></table>
</template>
