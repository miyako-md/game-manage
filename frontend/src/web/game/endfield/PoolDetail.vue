<script setup>
import { computed, ref, watch } from 'vue'
import { gachaArtwork } from '../../../endfield-reports.js'
import { pullDay } from '../../../endfield-gacha-api.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Fold from '@/tools/Fold.vue'
import Artwork from './Artwork.vue'
import ShareBar from './ShareBar.vue'
import { categoryPity, categoryView, countLabel, useGacha } from './gacha.js'
import { shown } from './profile.js'

/** One category at a time: an operator pool type, or all weapon banners. The model names the reader's own choice, '' for the first. */
const chosen = defineModel({ type: String, default: '' })
const STEP = 10
const { pools, categories } = useGacha(), limit = ref(STEP)
const current = computed(() => categories.value.find(category => category.key === chosen.value) || categories.value[0])
// A category that is gone after a sync no longer filters the record list either.
watch(categories, list => { if (chosen.value && !list.some(category => category.key === chosen.value)) chosen.value = '' })
watch(() => current.value?.key, () => { limit.value = STEP })
const view = computed(() => categoryView(current.value, pools.value)), weapon = computed(() => current.value.kind === 'weapon')
const facts = computed(() => {
  const { category, pace } = view.value, pulls = item => item ? `${item.pulls} 抽` : '—'
  return [['总抽数', shown(category.total), category.free ? `含免费 ${category.free} 次` : ''], ['六星', shown(category.six_star)], ['五星', shown(category.five_star)], ['平均出六星', pace.average == null ? '—' : `${pace.average} 抽`],
    ['最快出六星', pulls(pace.fastest), pace.fastest?.name], ['最慢出六星', pulls(pace.slowest), pace.slowest?.name]]
})
// Banners when there are several, otherwise the draws of the only one.
const amount = computed(() => view.value.split ? view.value.banners.length : view.value.banners[0].rows.length)
const banners = computed(() => view.value.split ? view.value.banners.slice(0, limit.value) : view.value.banners.map(group => ({ ...group, rows: group.rows.slice(0, limit.value) })))
const flag = category => category.pending ? '部分待同步' : category.gaps ? '记录有缺口' : ''
</script>
<template>
  <Fold title="按卡池查看" note="每一期的抽数、稀有度和六星">
    <ToggleGroup type="single" variant="outline" :model-value="current.key" class="flex-wrap" :spacing="1" aria-label="选择卡池" @update:model-value="value => { if (value) chosen = value }"><ToggleGroupItem v-for="category in categories" :key="category.key" :value="category.key" class="h-auto flex-col items-start gap-0 px-3 py-1.5"><span class="font-medium">{{ category.label }}<i v-if="flag(category)" class="ml-1.5 inline-block size-1.5 rounded-full bg-(--line) align-middle" :title="flag(category)" /></span><span class="text-muted-foreground text-[13px]">{{ category.kind === 'weapon' ? '当期已垫' : '已垫' }} {{ countLabel(categoryPity(category)) }}</span></ToggleGroupItem></ToggleGroup>
    <div class="mt-4 flex flex-wrap items-start gap-x-10 gap-y-4 border-b pb-4">
      <div><p class="text-muted-foreground text-[13px]">{{ weapon ? '当期已垫' : '已垫' }}</p><p><b class="text-4xl font-semibold">{{ countLabel(view.pity) }}</b>{{ view.pity ? ' 抽' : '' }}</p><p class="text-muted-foreground text-[13px]">{{ weapon ? `${view.category.latest.label}，` : '' }}距上次六星</p></div>
      <dl class="flex flex-wrap gap-x-8 gap-y-3"><div v-for="[label, value, note] in facts" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="text-xl font-semibold">{{ value }}</dd><dd v-if="note" class="text-muted-foreground text-[13px]">{{ note }}</dd></div></dl>
    </div>
    <div class="border-b py-4"><ShareBar :label="`${view.category.label}的稀有度`" :total="view.category.total ?? undefined" :parts="view.shares.map(part => ({ key: part.field, label: part.label, value: part.count }))" /></div>
    <p v-if="flag(view.category)" class="mt-3">{{ flag(view.category) }}。记录不连续时，跨缺口的抽数以 ≥ 表示已知的最少值。</p>
    <h3 class="mt-4 font-medium">{{ view.split ? `按期统计，共 ${view.banners.length} 期` : `六星记录，共 ${view.category.history_total ?? view.category.history.length} 次` }}<span v-if="view.range" class="text-muted-foreground ml-2 text-[13px] font-normal">{{ view.range }}</span></h3>
    <p v-if="!view.split && !view.category.history.length" class="text-muted-foreground border-b py-3">这个卡池还没有六星记录。</p>
    <table v-else class="w-full table-fixed"><caption class="sr-only">{{ view.category.label }}的六星记录</caption><colgroup><col class="w-36 sm:w-64" /><col /></colgroup><thead class="sr-only"><tr><th scope="col">名称</th><th scope="col">抽数</th></tr></thead>
      <tbody v-for="group in banners" :key="group.key">
        <tr v-if="view.split" class="border-b"><th colspan="2" scope="rowgroup" class="pt-4 pb-1.5 text-left font-normal"><span class="flex flex-wrap items-baseline justify-between gap-x-4"><span><b class="font-semibold">{{ group.name }}</b><span class="text-muted-foreground ml-2 text-[13px]">{{ group.range }}</span></span><span class="text-[13px]">{{ group.pity ? `已垫 ${countLabel(group.pity)}，` : '' }}{{ group.total == null ? '抽数未知' : `${group.total} 抽` }}，六星 {{ shown(group.six_star) }}，五星 {{ shown(group.five_star) }}</span></span></th></tr>
        <tr v-for="(row, index) in group.rows" :key="index" class="border-b">
          <th scope="row" class="py-1.5 pr-3 text-left font-normal"><div class="flex items-center gap-2.5"><Artwork :src="gachaArtwork(row.item, view.category.kind)" :name="row.name" class="size-9" /><div class="min-w-0"><p class="truncate font-medium">{{ row.name }}</p><p class="text-muted-foreground truncate text-xs">{{ [row.banner, pullDay(row.item.obtained_at)].filter(Boolean).join('，') }}</p></div></div></th>
          <td class="py-1.5"><span class="flex items-center gap-2"><i v-if="row.width" aria-hidden="true" class="h-4 shrink-0 rounded-r-[4px]" :class="row.least ? '[background:repeating-linear-gradient(135deg,var(--line)_0_4px,color-mix(in_oklab,var(--line)_45%,var(--background))_4px_8px)]' : 'bg-(--line)'" :style="{ width: `calc((100% - 7rem) * ${row.width / 100})` }" /><span class="whitespace-nowrap" :class="!row.width && 'text-muted-foreground'">{{ row.text }}</span><Badge v-if="row.tag" variant="secondary">{{ row.tag }}</Badge></span></td>
        </tr>
        <tr v-if="view.split && (!group.rows.length || group.missing)" class="border-b"><td colspan="2" class="text-muted-foreground py-1.5 text-[13px]">{{ group.rows.length ? `另有 ${group.missing} 次六星不在已展示的历史中。` : group.six_star ? '本期的六星不在已展示的历史中。' : group.six_star === 0 ? '本期没有出六星。' : '本期是否出六星未知。' }}</td></tr>
      </tbody>
    </table>
    <Button v-if="amount > limit" size="sm" variant="outline" class="mt-3" @click="limit += STEP">再显示 {{ Math.min(STEP, amount - limit) }} {{ view.split ? '期' : '条' }}</Button>
    <p class="text-muted-foreground mt-3 max-w-prose text-[13px]"><template v-if="view.ruler">横条按{{ weapon ? '武器' : '干员' }}卡池中最长的一次绘制，标尺是 {{ view.ruler }} 抽，不代表保底。斜纹和 ≥ 表示已知的最少抽数。</template>{{ view.split && !weapon ? '六星的抽数从同类卡池上一次六星算起，可能包含上一期的垫抽。' : '' }}<template v-if="view.category.history_truncated === true">这里只有最近 {{ view.category.history_available }} 次六星，账本共 {{ view.category.history_total }} 次，更早的可以在逐条记录中查看或导出。</template><template v-else-if="!weapon && view.category.history_truncated == null">六星历史是否完整未知。</template></p>
  </Fold>
</template>
