<script setup>
import { computed } from 'vue'
import { ArrowRightIcon } from '@lucide/vue'
import { archivePortrait } from '../../archive-art.js'
import { verifiedCap } from '../../draw-archive.js'
import { heroCandidates } from '@/app/art.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import PoolStats from '@/tools/PoolStats.vue'
import PullRound from '@/tools/PullRound.vue'
import PullScreen from '@/tools/PullScreen.vue'
import { cardsOf, figuresOf, ROW } from '@/tools/pulls.js'
import ShareBars from './wuwa/ShareBars.vue'

const { vm } = defineProps({ vm: { type: Object, required: true } })
const high = vm.ak ? '六星' : '五星'
const pools = computed(() => vm.stats.pools.map(({ id, label }) => ({ key: id, label })))
const cap = computed(() => verifiedCap(vm.game, vm.pool, vm.confirmed))
const figures = computed(() => figuresOf({ count: vm.pool.pity, cap: cap.value, average: vm.pool.average, total: vm.pool.total }, '平均间隔'))
// The source is a user's archive. Neither an unknown rank nor the first high pull proves a full interval.
const cards = computed(() => cardsOf(vm.pool.events.slice(0, ROW).map(row => {
  const art = [archivePortrait(vm.game, row)].filter(Boolean)
  const item = !vm.ak && (['12', '22'].includes(row.pool) || row.kind === '光锥')
  return { name: row.name, count: row.interval, item, ...item ? { pictures: art } : { faces: art, look: vm.ak ? 'plate' : 'glow' } }
})))
const distribution = computed(() => {
  const levels = vm.ak ? [6, 5, 4, 3] : [5, 4, 3]
  if (vm.pool.unknown) levels.push('?')
  return levels.map(rank => ({ label: rank === '?' ? '未知' : rank + ' 星', value: vm.pool.counts[rank] || 0 }))
})
const analytics = computed(() => ({
  updated_at: vm.profile.updated_at,
  pools: vm.stats.pools.map(p => ({
    ...p, coverage: 'exact', pity_status: p.pity == null ? 'unknown' : 'exact',
    source: vm.demo ? '演示记录' : '已归档的' + vm.meta.action + '记录',
  })),
}))
function details() {
  Object.assign(vm.filters, { pool: vm.pool.id, month: '', rank: String(vm.meta.high), query: '', page: 1 })
  vm.select('records')
}
</script>
<template>
  <div class="flex min-w-0 flex-col gap-7">
    <PullScreen :game="vm.game" :title="'最近的' + high" :cards="cards" :art="heroCandidates(vm.game)"
      :note="vm.pool.label + ' · 共 ' + vm.pool.high + ' 次'" :empty="'此池的已知记录里还没有' + high + '。'">
      <PullRound :game="vm.game" :pools="pools" :pool="vm.pool.id" :count="vm.pool.pity" :cap="cap"
        :caption="'记录内未出' + high + '的抽数'" :figures="figures" :note="vm.rule" @update:pool="vm.poolId = $event">
        <label v-if="!vm.ak && vm.pool.id !== '2' && vm.pool.pity != null" class="flex cursor-pointer items-center gap-2.5 text-sm font-medium">
          <Checkbox v-model="vm.confirmed" aria-label="确认记录连续" />我已核对上次五星以来没有缺页
        </label>
        <Button v-if="vm.pool.high" variant="outline" size="sm" @click="details">查看明细<ArrowRightIcon data-icon="inline-end" /></Button>
      </PullRound>
    </PullScreen>
    <section class="panel min-w-0 space-y-4 p-4 md:p-6">
      <div class="flex flex-wrap items-baseline justify-between gap-2">
        <h2 class="title section-title text-xl">星级分布</h2>
        <p class="text-muted-foreground text-sm">本池累计 {{ vm.pool.total }} 抽 · 最近{{ vm.meta.action }}于 {{ vm.pool.latest }}</p>
      </div>
      <ShareBars :rows="distribution" :max="vm.pool.total" label="星级分布" unit=" 抽" shares />
      <PoolStats v-model:chosen="vm.poolId" :data="analytics" :rarity="high"
        :hint="'只计算档案内的抽数。缺少前一次' + high + '或中途星级不明时，不计算间隔。'" />
    </section>
  </div>
</template>
