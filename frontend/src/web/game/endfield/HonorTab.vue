<script setup>
import { computed, ref, watch } from 'vue'
import { medalCategoryParts, platedSummary, selectMedals } from '../../../endfield-reports.js'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import Artwork from './Artwork.vue'
import Figures from './Figures.vue'
import ProfileGate from './ProfileGate.vue'
import ShareBar from './ShareBar.vue'
import { rows, shown, timeOf } from './profile.js'
import { useSources } from './sources.js'

const STEP = 40, ALL = 'all'
const { report } = useSources()
const honor = computed(() => report.value.honor), medals = computed(() => rows(honor.value.items))
const search = ref(''), category = ref(ALL), sort = ref('recent'), limit = ref(STEP)
// Categories travel as JSON, so that “no category” stays apart from a category with that name.
const categories = computed(() => [...new Set(medals.value.map(item => item.category ?? null))].sort((a, b) => a == null ? 1 : b == null ? -1 : a.localeCompare(b, 'zh-CN')))
const found = computed(() => selectMedals(medals.value, { search: search.value, category: category.value === ALL ? undefined : JSON.parse(category.value), sort: sort.value }))
watch([search, category, sort], () => { limit.value = STEP })
function clear() { search.value = ''; category.value = ALL }
const share = computed(() => medalCategoryParts(medals.value).map(part => ({ ...part, key: String(part.key) })))
const facts = computed(() => {
  const plating = platedSummary(medals.value)
  // A partial count of plated medals would read as the total.
  return [['来源成就总数', honor.value.summary?.declared_count], ['已记录奖章', honor.value.summary?.listed_count], ...(plating.listed && plating.known === plating.listed ? [['已镀层', plating.plated]] : [])]
})
const plated = medal => medal.is_plated === true ? '已镀层' : medal.is_plated === false ? '未镀层' : '镀层未知'
</script>
<template>
  <ProfileGate shows="已获得的奖章、分类与镀层">
    <Block title="光荣之路" :note="medals.length ? `显示 ${found.length} / ${medals.length} 枚已记录的奖章` : ''">
      <Figures :rows="facts" class="border-b pb-3" />
      <div v-if="share.length > 1" class="border-b py-4"><h3 class="mb-1.5 font-medium">分类</h3><ShareBar :parts="share" label="已记录奖章的分类" unit=" 枚" /></div>
      <p v-if="!medals.length" class="text-muted-foreground py-4">{{ honor.available === true ? '档案里没有奖章记录。' : '来源没有提供奖章详情，点“同步”后再看。' }}</p>
      <template v-else>
        <div class="flex flex-wrap gap-2 py-3"><Input v-model="search" type="search" class="w-full sm:w-56" aria-label="查找奖章" placeholder="输入奖章名称" />
          <Select v-model="category"><SelectTrigger aria-label="奖章分类"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem :value="ALL">全部分类</SelectItem><SelectItem v-for="value in categories" :key="JSON.stringify(value)" :value="JSON.stringify(value)">{{ value || '未提供分类' }}</SelectItem></SelectGroup></SelectContent></Select>
          <Select v-model="sort"><SelectTrigger aria-label="排序"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="recent">最近获得优先</SelectItem><SelectItem value="oldest">最早获得优先</SelectItem><SelectItem value="source">来源顺序</SelectItem></SelectGroup></SelectContent></Select></div>
        <div v-if="!found.length" class="border-t py-6"><p class="text-muted-foreground">没有匹配的奖章。</p><Button size="sm" variant="outline" class="mt-2" @click="clear">清除筛选</Button></div>
        <table v-else class="w-full"><caption class="sr-only">已记录的奖章</caption><thead class="text-muted-foreground text-left text-[13px]"><tr class="border-y"><th scope="col" class="py-1.5 font-normal">奖章</th><th scope="col" class="px-2 py-1.5 font-normal max-md:hidden">分类</th><th scope="col" class="px-2 py-1.5 text-right font-normal">等级</th><th scope="col" class="px-2 py-1.5 pl-8 font-normal max-md:hidden">镀层</th><th scope="col" class="px-2 py-1.5 font-normal max-md:hidden">获得时间</th></tr></thead>
          <tbody><tr v-for="(medal, index) in found.slice(0, limit)" :key="medal.id ?? index" class="border-b"><th scope="row" class="py-1.5 pr-2 text-left font-normal"><div class="flex items-center gap-3"><Artwork :src="medal.icon_url" :name="medal.name || '奖章'" class="size-10" /><div class="min-w-0"><p class="font-medium [overflow-wrap:anywhere]">{{ medal.name || '未命名奖章' }}</p><p class="text-muted-foreground text-[13px] md:hidden">{{ medal.category || '未提供分类' }}，{{ plated(medal) }}，{{ medal.obtained_at ? `获得于 ${timeOf(medal.obtained_at)}` : '获得时间未知' }}</p></div></div></th><td class="px-2 max-md:hidden" :class="!medal.category && 'text-muted-foreground'">{{ medal.category || '未提供分类' }}</td><td class="px-2 text-right" :class="medal.level == null && 'text-muted-foreground'">{{ shown(medal.level) }}</td><td class="px-2 pl-8 max-md:hidden" :class="medal.is_plated !== true && 'text-muted-foreground'">{{ plated(medal) }}</td><td class="px-2 whitespace-nowrap max-md:hidden" :class="!medal.obtained_at && 'text-muted-foreground'">{{ timeOf(medal.obtained_at) }}</td></tr></tbody></table>
        <Button v-if="found.length > limit" size="sm" variant="outline" class="mt-3" @click="limit += STEP">再显示 {{ Math.min(STEP, found.length - limit) }} 枚</Button>
      </template>
    </Block>
  </ProfileGate>
</template>
