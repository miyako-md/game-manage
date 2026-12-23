<script setup>
import { computed, defineAsyncComponent, ref } from 'vue'
import { ENDFIELD_GUIDE_LINKS, ENDFIELD_GUIDE_NOTE } from '../../../endfield-guide-links.js'
import { hasTemplateIds, operatorArtwork, phaseParts, rarityParts, selectOperators } from '../../../endfield-reports.js'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import OutLink from '@/components/OutLink.vue'
import RoleCard from '@/components/RoleCard.vue'
import Figures from './Figures.vue'
import OperatorSheet from './OperatorSheet.vue'
import ProfileGate from './ProfileGate.vue'
import ShareBar from './ShareBar.vue'
import { nameOf, rows, shown } from './profile.js'
import { useSources } from './sources.js'

// The guides are a large text file, read only by those who open them.
const Guides = defineAsyncComponent(() => import('./Guides.vue'))
const { report, skland } = useSources()
const summary = computed(() => report.value.training?.summary || {}), operators = computed(() => rows(report.value.training?.items))
const facts = computed(() => [['已记录干员', summary.value.listed_count], ['来源干员数', summary.value.declared_count],
  ['已知等级均值', summary.value.average_level == null ? null : Number(summary.value.average_level.toFixed(1)), summary.value.known_levels == null ? '' : `${summary.value.known_levels} 名有等级记录`], ['最高已知等级', summary.value.max_level]])
const rarityShare = computed(() => rarityParts(summary.value.rarity_counts)), phaseShare = computed(() => phaseParts(summary.value.phase_counts))

const search = ref(''), rarity = ref('all'), profession = ref('all'), chosen = ref('')
// Newest first needs the game's own numbers, which many rosters lack.
const newest = computed(() => hasTemplateIds(operators.value)), sort = computed({ get: () => chosen.value || (newest.value ? 'newest' : 'level'), set: value => { chosen.value = value } })
const sorts = computed(() => [...(newest.value ? [['newest', '从新到旧']] : []), ['level', '等级从高到低'], ['rarity', '稀有度从高到低'], ['potential', '潜能从高到低'], ['name', '姓名']])
const rarities = computed(() => [...new Set(operators.value.map(item => item.rarity).filter(value => value != null))].sort((a, b) => b - a))
const professions = computed(() => [...new Set(operators.value.map(item => nameOf(item.profession)).filter(value => value !== '未知'))])
const selected = computed(() => selectOperators(operators.value, { search: search.value, rarity: rarity.value === 'all' ? '' : rarity.value, profession: profession.value === 'all' ? '' : profession.value, sort: sort.value }))
function clear() { search.value = ''; rarity.value = profession.value = 'all' }

const opened = ref(null), guidesOpen = ref(false)
const open = operator => { if (operator.id) opened.value = operator }
</script>
<template>
  <div class="flex flex-col gap-8">
    <ProfileGate shows="稀有度与精英阶段分布，以及每名干员的等级、配装和技能">
      <Block title="全员练度" plain :note="`显示 ${selected.length} / ${operators.length} 名`">
        <Figures :rows="facts" class="border-b pb-3" />
        <div v-if="rarityShare.length || phaseShare.length" class="grid gap-x-10 gap-y-4 border-b py-4 md:grid-cols-2"><div v-if="rarityShare.length"><h3 class="mb-1.5 font-medium">稀有度</h3><ShareBar :parts="rarityShare" :total="summary.listed_count ?? undefined" label="干员稀有度分布" unit=" 名" /></div><div v-if="phaseShare.length"><h3 class="mb-1.5 font-medium">精英阶段</h3><ShareBar rising :parts="phaseShare" :total="summary.listed_count ?? undefined" label="精英阶段分布" unit=" 名" /></div></div>
        <div class="flex flex-wrap gap-2 py-4">
          <Input v-model="search" type="search" class="w-full sm:w-56" aria-label="查找干员" placeholder="输入姓名或编号" />
          <Select v-model="rarity"><SelectTrigger aria-label="稀有度"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部稀有度</SelectItem><SelectItem v-for="value in rarities" :key="value" :value="String(value)">{{ value }}★</SelectItem></SelectGroup></SelectContent></Select>
          <Select v-model="profession"><SelectTrigger aria-label="职业"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部职业</SelectItem><SelectItem v-for="value in professions" :key="value" :value="value">{{ value }}</SelectItem></SelectGroup></SelectContent></Select>
          <Select v-model="sort"><SelectTrigger aria-label="排序"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="[value, label] in sorts" :key="value" :value="value">{{ label }}</SelectItem></SelectGroup></SelectContent></Select>
        </div>
        <div v-if="!selected.length" class="panel px-4 py-6"><p class="text-muted-foreground">{{ operators.length ? '没有匹配的干员。' : '还没有干员资料。' }}</p><Button v-if="operators.length" size="sm" variant="outline" class="mt-2" @click="clear">清除筛选</Button></div>
        <ul v-else aria-label="干员练度，选择一名查看配装" class="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:gap-4 lg:grid-cols-4 xl:grid-cols-5">
          <RoleCard v-for="(operator, index) in selected" :key="operator.id || index" plate :name="shown(operator.name)" :label="`${shown(operator.name)}，查看配装`" :disabled="!operator.id" :candidates="[operatorArtwork(operator, { portrait: true }), operatorArtwork(operator)].filter(Boolean)" :tint="operator.rarity >= 6 ? 'var(--line)' : operator.rarity === 5 ? '#a77cf0' : 'var(--input)'" :tag="operator.rarity == null ? '稀有度未知' : `${operator.rarity}★`" :level="operator.level" :notes="[`精英阶段 ${shown(operator.evolve_phase ?? operator.phase)}，潜能 ${shown(operator.potential)}`, `${nameOf(operator.profession)}，${nameOf(operator.property)}`]" @open="open(operator)" />
        </ul>
      </Block>
    </ProfileGate>
    <Block title="干员培养攻略">
      <template #actions><Button size="sm" variant="outline" :aria-expanded="guidesOpen" @click="guidesOpen = !guidesOpen">{{ guidesOpen ? '收起攻略' : '查看攻略' }}</Button></template>
      <Guides v-if="guidesOpen" :operators="skland ? operators : []" />
      <p v-else class="text-muted-foreground">按干员查找配队和武器建议。{{ skland ? '' : '不需要授权也能看，连接森空岛后可以和你的干员对照。' }}</p>
      <div class="mt-4 border-t pt-3"><h3 class="font-medium">外部攻略</h3><ul class="mt-1 flex flex-col gap-1"><li v-for="link in ENDFIELD_GUIDE_LINKS" :key="link.url"><OutLink :href="link.url" referrerpolicy="no-referrer">{{ link.label }}</OutLink></li></ul><p class="text-muted-foreground mt-1 text-[13px]">{{ ENDFIELD_GUIDE_NOTE }}。</p></div>
    </Block>
    <OperatorSheet :operator="opened" :operators="operators" @close="opened = null" />
  </div>
</template>
