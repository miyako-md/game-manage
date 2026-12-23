<script setup>
import { computed, ref, watch } from 'vue'
import { medalCategoryParts, platedSummary, selectMedals } from '../../../endfield-reports.js'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import Numbers from '../progress/Numbers.vue'
import Artwork from './Artwork.vue'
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
    <Block title="光荣之路" plain :note="medals.length ? `显示 ${found.length} / ${medals.length} 枚已记录的奖章` : ''">
      <div class="panel grid items-center gap-x-10 gap-y-4 px-4 py-4 md:px-5 lg:grid-cols-[auto_minmax(0,1fr)]"><Numbers :rows="facts" /><ShareBar v-if="share.length > 1" :parts="share" label="已记录奖章的分类" unit=" 枚" /></div>
      <p v-if="!medals.length" class="panel text-muted-foreground mt-3.5 px-4 py-5">{{ honor.available === true ? '档案里没有奖章记录。' : '来源没有提供奖章详情，点“同步”后再看。' }}</p>
      <template v-else>
        <div class="flex flex-wrap gap-2 py-3.5"><Input v-model="search" type="search" class="w-full sm:w-56" aria-label="查找奖章" placeholder="输入奖章名称" />
          <Select v-model="category"><SelectTrigger aria-label="奖章分类"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem :value="ALL">全部分类</SelectItem><SelectItem v-for="value in categories" :key="JSON.stringify(value)" :value="JSON.stringify(value)">{{ value || '未提供分类' }}</SelectItem></SelectGroup></SelectContent></Select>
          <Select v-model="sort"><SelectTrigger aria-label="排序"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="recent">最近获得优先</SelectItem><SelectItem value="oldest">最早获得优先</SelectItem><SelectItem value="source">来源顺序</SelectItem></SelectGroup></SelectContent></Select></div>
        <div v-if="!found.length" class="panel px-4 py-5"><p class="text-muted-foreground">没有匹配的奖章。</p><Button size="sm" variant="outline" class="mt-2" @click="clear">清除筛选</Button></div>
        <ul v-else aria-label="已记录的奖章" class="grid grid-cols-2 gap-2.5 md:gap-3.5 lg:grid-cols-3 xl:grid-cols-4 3xl:grid-cols-6"><li v-for="(medal, index) in found.slice(0, limit)" :key="medal.id ?? index" class="panel flex items-center gap-3.5 px-3.5 py-3 max-sm:flex-col max-sm:items-start max-sm:gap-2" :class="medal.is_plated === true && 'border-[color-mix(in_oklab,var(--line)_50%,var(--border))]'"><Artwork :src="medal.icon_url" :name="medal.name || '奖章'" class="size-14" /><div class="min-w-0"><p class="leading-snug font-semibold [overflow-wrap:anywhere]">{{ medal.name || '未命名奖章' }}</p><p class="text-muted-foreground mt-0.5 text-[13px]">{{ medal.category || '未提供分类' }}，等级 {{ shown(medal.level) }}</p><p class="text-[13px]"><span :class="medal.is_plated === true ? 'font-medium text-(--line-text)' : 'text-muted-foreground'">{{ plated(medal) }}</span><span class="text-muted-foreground">，{{ medal.obtained_at ? timeOf(medal.obtained_at).slice(0, 10) : '获得时间未知' }}</span></p></div></li></ul>
        <Button v-if="found.length > limit" size="sm" variant="outline" class="mt-3.5" @click="limit += STEP">再显示 {{ Math.min(STEP, found.length - limit) }} 枚</Button>
      </template>
    </Block>
  </ProfileGate>
</template>
