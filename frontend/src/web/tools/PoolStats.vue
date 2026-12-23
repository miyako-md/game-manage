<script setup>
import { computed, ref, watch } from 'vue'
import { countText, periodStats } from '../../gacha-analytics.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import PullCards from '@/components/PullCards.vue'

/** Statistics of one pool, all time or one month. `data` is the server's analytics object: { pools, timezone, updated_at }. */
const props = defineProps({ data: Object, rarity: { type: String, required: true }, hint: String, game: { type: String, required: true } })
const chosen = ref(''), month = ref('all'), limit = ref(10)
const pools = computed(() => props.data?.pools || []), pool = computed(() => pools.value.find(row => row.id === chosen.value) || pools.value[0])
const months = computed(() => [...new Set([...Object.keys(pool.value.months), ...pool.value.events.map(event => event.time?.slice(0, 7) || 'unknown')])].sort().reverse())
watch(pool, (now, before) => { if (!now || before?.id !== now.id || (month.value !== 'all' && !months.value.includes(month.value))) month.value = 'all' })
watch([month, pool], () => { limit.value = 10 })
const stats = computed(() => periodStats(pool.value, month.value === 'all' ? '' : month.value))
const longest = computed(() => Math.max(1, ...stats.value.events.map(event => event.interval || 0)))
const updated = computed(() => {
  const raw = pool.value.updated_at || props.data.updated_at
  if (!raw) return '未知'
  return !/(Z|[+-]\d\d:\d\d)$/.test(raw) || !Number.isFinite(Date.parse(raw)) ? raw : new Date(raw).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', hour12: false }) + '（北京时间）'
})
const sentence = value => value ? /[。！？]$/.test(value.trim()) ? value.trim() : value.trim() + '。' : ''
const facts = computed(() => [[month.value === 'all' ? '累计抽数' : '当月抽数', countText(stats.value.total, pool.value.coverage)], [`记录到的 ${props.rarity}`, stats.value.events.length], ['平均间隔', stats.value.average ?? '—'], ['最短 / 最长', `${stats.value.min ?? '—'} / ${stats.value.max ?? '—'}`], ['已垫', countText(pool.value.pity, pool.value.pity_status)]])
</script>
<template>
  <Block v-if="pool" title="分池统计">
    <template #actions><div class="flex flex-wrap gap-2">
      <Select :model-value="pool.id" @update:model-value="value => chosen = value"><SelectTrigger size="sm" aria-label="统计的卡池"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="row in pools" :key="row.id" :value="row.id">{{ row.label }}</SelectItem></SelectGroup></SelectContent></Select>
      <Select v-model="month"><SelectTrigger size="sm" aria-label="统计的月份"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部月份</SelectItem><SelectItem v-for="value in months" :key="value" :value="value">{{ value === 'unknown' ? '月份未知' : value }}</SelectItem></SelectGroup></SelectContent></Select>
    </div></template>
    <dl class="flex flex-wrap gap-x-8 gap-y-3 border-b pb-3"><div v-for="[label, value] in facts" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="text-xl font-semibold">{{ value }}</dd></div></dl>
    <p v-if="pool.remaining != null || pool.target_remaining != null" class="mt-2">{{ [pool.remaining != null && `距 ${rarity} 保底最多 ${pool.remaining} 抽`, pool.target_remaining != null && `距目标保底最多 ${pool.target_remaining} 抽`].filter(Boolean).join('，') }}</p>
    <p v-if="stats.missRate != null" class="mt-1">可以核实的 UP 命中 {{ stats.hits }} / {{ stats.hits + stats.misses }}，歪率 {{ stats.missRate }}%，最长连歪 {{ stats.longest }} 次</p>
    <PullCards class="mt-4" :game="game" :rows="stats.events.map(event => ({ name: event.name, count: event.interval > 0 ? event.interval : null }))" />
    <table v-if="stats.events.length" class="mt-3 w-full"><caption class="sr-only">{{ pool.label }}的 {{ rarity }} 记录</caption><thead class="sr-only"><tr><th scope="col">名称</th><th scope="col">间隔</th><th scope="col">结果</th></tr></thead>
      <tbody><tr v-for="(event, index) in stats.events.slice(0, limit)" :key="index" class="border-b"><th scope="row" class="w-40 py-1.5 pr-3 text-left font-normal"><span class="block font-medium">{{ event.name || '未知物品' }}</span><span class="text-muted-foreground text-xs">{{ event.time || '时间未知' }}</span></th><td class="py-1.5"><span v-if="event.interval > 0" class="flex items-center gap-2"><i class="h-4 rounded-r-[4px]" :class="event.up === false ? 'bg-[color-mix(in_oklab,var(--line)_38%,var(--background))]' : 'bg-(--line)'" :style="{ width: event.interval / longest * 78 + '%' }" />{{ event.interval }}</span><span v-else class="text-muted-foreground">间隔未知</span></td><td class="w-16 py-1.5 text-right"><Badge v-if="event.up != null" :variant="event.up ? 'secondary' : 'outline'">{{ event.up ? 'UP' : '非 UP' }}</Badge></td></tr></tbody></table>
    <p v-else class="text-muted-foreground border-b py-4">这个范围里没有 {{ rarity }} 记录。</p>
    <Button v-if="limit < stats.events.length" size="sm" variant="outline" class="mt-3" @click="limit += 20">再显示 {{ Math.min(20, stats.events.length - limit) }} 条</Button>
    <p class="text-muted-foreground mt-3 max-w-prose text-[13px]">{{ [pool.source, `更新于 ${updated}`].filter(Boolean).join('，') }}。{{ sentence(pool.note) }}{{ sentence(hint) }}间隔按出货月份统计，垫抽不随月份变化。缺少当期 UP 或继承依据时，不推算目标保底和歪率。</p>
  </Block>
</template>
