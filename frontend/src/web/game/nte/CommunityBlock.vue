<script setup>
import { computed, ref, watch } from 'vue'
import { RefreshCwIcon } from '@lucide/vue'
import { displayBeijing } from '../../../time.js'
import { roleId } from '../../../nte-roles.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Block from '@/components/Block.vue'
import PullCards from '@/components/PullCards.vue'
import Meter from '@/components/Meter.vue'
import { readAt } from '@/app/format.js'
import { useGame } from '../use-game.js'
import Choice from './Choice.vue'
import Part from './Part.vue'
import Thumb from './Thumb.vue'
import { useExpired } from './expired.js'
import { communityView, list, pullPictures, show } from './model.js'

/** What the community card tells: recent totals and the S pulls. It does not know the pity of now, and nothing here guesses it. */
const STEP = 10
const { snapshots, now, syncing, sync } = useGame(), expired = useExpired()
const view = computed(() => communityView(snapshots.value.gacha?.payload))
const icons = computed(() => new Map(list(snapshots.value.roles?.payload?.entries).map(role => [roleId(role), role.icon_url])))
const chosen = ref(''), limit = ref(STEP)
const pool = computed(() => view.value.pools[Number(chosen.value)] && chosen.value !== '' ? view.value.pools[Number(chosen.value)] : null)
const pulls = computed(() => pool.value ? view.value.pulls.filter(row => row.poolKey === pool.value.key) : view.value.pulls)
watch(() => view.value.pools.length, count => { if (Number(chosen.value) >= count) chosen.value = '' })
watch(chosen, () => { limit.value = STEP })
// A bar is measured against the limit of its pool. Without one, only the number is shown.
const share = row => row.pity != null && row.guarantee ? Math.min(100, row.pity / row.guarantee * 100) : null
const facts = computed(() => [['近期评价', view.value.title || '没有评价'], ['统计抽数', show(view.value.totalDraws)], ['出 S 次数', show(view.value.totalS)]])
const silent = computed(() => view.value.pools.filter(row => !row.listed).map(row => row.name))
</script>
<template>
  <Block title="社区统计" :note="snapshots.gacha?.fetched_at ? `塔吉多社区，读取于 ${readAt(snapshots.gacha.fetched_at, now)}` : '塔吉多社区'">
    <template #actions><Button size="sm" variant="outline" :disabled="syncing || expired" @click="sync('gacha')"><Spinner v-if="syncing" data-icon="inline-start" /><RefreshCwIcon v-else data-icon="inline-start" />{{ syncing ? '正在同步' : '同步社区统计' }}</Button></template>
    <p class="text-muted-foreground max-w-prose text-pretty pb-3">社区只提供近期的卡池汇总和已经出 S 的记录，没有当前垫抽，不能用来推算保底。{{ expired ? '授权已过期，重新授权后才能同步。' : '' }}</p>
    <Part cap="gacha" name="社区统计">
      <dl class="flex flex-wrap gap-x-10 gap-y-3 border-b pb-3"><div v-for="[label, value] in facts" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="text-2xl font-semibold [overflow-wrap:anywhere]">{{ value }}</dd></div></dl>
      <p v-if="!view.pools.length" class="text-muted-foreground border-b py-6">没有卡池统计。</p>
      <template v-else>
        <table class="w-full"><caption class="sr-only">各卡池的近期统计</caption><thead class="text-muted-foreground text-[13px]"><tr class="border-b"><th scope="col" class="py-1.5 text-left font-normal">卡池</th><th scope="col" class="w-16 text-right font-normal">抽数</th><th scope="col" class="w-16 text-right font-normal">出 S</th><th scope="col" class="w-20 text-right font-normal">平均出 S</th><th scope="col" class="w-2/5 pl-8 text-left font-normal max-sm:hidden">平均与本池保底</th></tr></thead>
          <tbody><tr v-for="row in view.pools" :key="row.key" class="border-b"><th scope="row" class="py-2.5 pr-2 text-left font-medium [overflow-wrap:anywhere]">{{ row.name }}</th><td class="text-right">{{ show(row.draws) }}</td><td class="text-right">{{ show(row.sCount) }}</td><td class="text-right font-semibold">{{ row.average == null ? '未知' : Number(row.average.toFixed(1)) }}</td><td class="pl-8 max-sm:hidden"><span v-if="row.reach" class="flex items-center gap-3"><Meter game="nte" :label="`${row.name}平均出 S 抽数`" :value="row.average" :max="row.guarantee" /><span class="text-muted-foreground shrink-0 text-[13px]">保底 {{ row.guarantee }} 抽</span></span><span v-else class="text-muted-foreground text-[13px]">{{ row.guarantee ? `保底 ${row.guarantee} 抽，平均未知` : '来源没有给出保底' }}</span></td></tr></tbody></table>
        <div class="mt-5 flex flex-wrap items-center justify-between gap-2 pb-1"><h3 class="font-semibold">已经出 S 的记录</h3><Choice v-model="chosen" label="记录的卡池" :options="[['', '全部卡池'], ...view.pools.map(row => [String(row.key), row.name])]" /></div>
        <p v-if="pool && !pool.listed" class="text-muted-foreground border-y py-4">来源没有提供这个卡池的明细。</p>
        <p v-else-if="!pulls.length" class="text-muted-foreground border-y py-4">{{ pool ? '这个卡池' : '社区' }}没有出 S 的记录。</p>
        <template v-else><PullCards class="mt-2 mb-3" game="nte" :rows="pulls.map(row => ({ name: row.name, count: row.pity, pictures: pullPictures(row.entry, icons) }))" />
        <table class="w-full"><caption class="sr-only">出 S 的记录，新的在前</caption><thead class="sr-only"><tr><th scope="col">名称</th><th scope="col">这次用了多少抽</th><th scope="col">社区评价</th></tr></thead>
          <tbody><tr v-for="row in pulls.slice(0, limit)" :key="row.key" class="border-b first:border-t"><th scope="row" class="w-1/2 py-2 pr-3 text-left font-normal sm:w-80"><span class="flex items-center gap-3"><Thumb :candidates="pullPictures(row.entry, icons)" :name="row.name" /><span class="min-w-0"><span class="block font-medium [overflow-wrap:anywhere]">{{ row.name }}</span><span class="text-muted-foreground block text-xs">{{ row.time == null ? '时间未提供' : displayBeijing(row.time) }}<span v-if="!pool" class="max-sm:block"><span class="max-sm:hidden"> · </span>{{ row.pool }}</span></span></span></span></th>
            <td><span v-if="row.pity != null" class="flex items-center gap-2"><i v-if="share(row) != null" class="h-4 min-w-0.5 rounded-r-[4px] bg-(--line)" :style="{ width: share(row) * 0.72 + '%' }" aria-hidden="true" /><span class="shrink-0"><b class="font-semibold">{{ row.pity }}</b> 抽</span></span><span v-else class="text-muted-foreground">抽数未提供</span></td>
            <td class="w-14 text-right"><Badge v-if="row.rating" :variant="row.tone === 'short' ? 'secondary' : 'outline'">{{ row.rating }}</Badge></td></tr></tbody></table></template>
        <Button v-if="pulls.length > limit" size="sm" variant="outline" class="mt-3" @click="limit += 20">再显示 {{ Math.min(20, pulls.length - limit) }} 条</Button>
        <p class="text-muted-foreground mt-3 max-w-prose text-pretty text-[13px]">横条是这一次出 S 用掉的抽数，按本池的保底抽数画，不是现在的垫抽。评价来自塔吉多{{ view.ratings.length ? `：${view.ratings.map(row => `${row.label} ${row.value} 次`).join('，')}` : '' }}。{{ silent.length ? `${silent.join('、')}没有提供明细。` : '' }}</p>
      </template>
    </Part>
  </Block>
</template>
