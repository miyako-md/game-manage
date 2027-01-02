<script setup>
import ArchivePortrait from './ArchivePortrait.vue'
import { ref } from 'vue'
import { ChevronLeftIcon, ChevronRightIcon, SearchIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import ArchiveSelect from './ArchiveSelect.vue'

const { vm } = defineProps({ vm: { type: Object, required: true } })
const list = ref(null)
function turn(delta) {
  vm.filters.page += delta
  const top = list.value.getBoundingClientRect().top
  if (top < 0) scrollBy({ top: top - 68, behavior: 'instant' })
}
function clear() {
  Object.assign(vm.filters, { pool: '', month: '', rank: '', query: '', page: 1 })
}
</script>
<template>
  <section ref="list" class="panel min-w-0 overflow-hidden">
    <div class="p-4 md:p-6">
      <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
        <h2 class="title section-title text-xl">逐抽明细</h2>
        <span class="text-muted-foreground mr-auto text-sm" role="status">共 {{ vm.filtered.length }} 抽 · UTC{{ vm.profile.timezone >= 0 ? '+' : '' }}{{ vm.profile.timezone }}</span>
        <Button size="sm" variant="ghost" @click="clear">重置筛选</Button>
      </div>
      <div class="mt-3 grid grid-cols-2 gap-2 lg:grid-cols-[1.4fr_1fr_1fr_0.85fr] md:gap-3">
        <label class="relative block min-w-0">
          <SearchIcon class="text-muted-foreground pointer-events-none absolute top-1/2 left-3 z-10 size-4 -translate-y-1/2" aria-hidden="true" />
          <Input v-model="vm.filters.query" type="search" aria-label="搜索名称或卡池" placeholder="名称或卡池" class="h-10 rounded-btn pl-9" />
        </label>
        <ArchiveSelect v-model="vm.filters.pool" label="筛选卡池">
          <option value="">全部卡池</option><option v-for="pool in vm.stats.pools" :key="pool.id" :value="pool.id">{{ pool.label }}</option>
        </ArchiveSelect>
        <ArchiveSelect v-model="vm.filters.month" label="筛选月份">
          <option value="">全部月份</option><option v-for="month in vm.months" :key="month" :value="month">{{ month }}</option>
        </ArchiveSelect>
        <ArchiveSelect v-model="vm.filters.rank" label="筛选星级">
          <option value="">全部星级</option>
          <option v-for="rank in vm.ak ? [6,5,4,3] : [5,4,3]" :key="rank" :value="String(rank)">{{ rank }} 星</option>
          <option v-if="vm.stats.pools.some(p => p.unknown)" value="?">未知星级</option>
        </ArchiveSelect>
      </div>
    </div>
    <table v-if="vm.rows.length" class="w-full table-fixed text-left text-sm">
      <caption class="sr-only">{{ vm.meta.action }}明细，按时间从新到旧排列</caption>
      <thead class="bg-muted text-muted-foreground">
        <tr>
          <th class="py-2.5 pl-4 font-medium md:pl-6">{{ vm.ak ? '干员' : '物品' }}</th>
          <th class="w-13 py-2.5 font-medium md:w-22">星级</th>
          <th class="hidden w-[30%] py-2.5 font-medium md:table-cell">卡池</th>
          <th class="w-27 py-2.5 pr-4 text-right font-medium md:w-46 md:pr-6">{{ vm.meta.action }}时间</th>
        </tr>
      </thead>
      <tbody class="divide-y">
        <tr v-for="row in vm.rows" :key="row.id" class="hover:bg-muted/40">
          <td class="py-3 pr-2 pl-4 [overflow-wrap:anywhere] md:pl-6">
            <ArchivePortrait class="mr-2" :game="vm.game" :row="row" :size="30" />
            <span class="font-medium">{{ row.name }}</span>
            <span v-if="row.isNew" class="ml-1 text-xs text-(--line-text)">初次获得</span>
            <span v-if="row.id.startsWith('manual:')" class="text-muted-foreground ml-1 text-xs">补录</span>
            <span class="text-muted-foreground mt-0.5 block text-xs md:hidden">{{ row.banner }}</span>
          </td>
          <td class="tabular-nums" :class="row.rank === vm.meta.high ? 'font-semibold text-amber-700 dark:text-amber-300' : 'text-muted-foreground'">{{ row.rank == null ? '未知' : row.rank + ' ★' }}</td>
          <td class="text-muted-foreground hidden pr-2 [overflow-wrap:anywhere] md:table-cell">{{ row.banner }}</td>
          <td class="text-muted-foreground pr-4 text-right text-[13px] tabular-nums md:pr-6"><time :datetime="row.time.replace(' ', 'T')">{{ row.time }}</time></td>
        </tr>
      </tbody>
    </table>
    <p v-else class="text-muted-foreground px-4 py-12 text-center">没有匹配的记录，请调整筛选条件。</p>
    <footer v-if="vm.pages > 1" class="flex flex-wrap items-center justify-center gap-3 border-t p-4">
      <Button variant="outline" size="sm" :disabled="vm.filters.page <= 1" @click="turn(-1)"><ChevronLeftIcon data-icon="inline-start" />上一页</Button>
      <span class="text-muted-foreground text-sm tabular-nums" aria-live="polite">{{ vm.filters.page }} / {{ vm.pages }}</span>
      <Button variant="outline" size="sm" :disabled="vm.filters.page >= vm.pages" @click="turn(1)">下一页<ChevronRightIcon data-icon="inline-end" /></Button>
    </footer>
  </section>
</template>
