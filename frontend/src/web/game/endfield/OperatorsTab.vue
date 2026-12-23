<script setup>
import { computed, defineAsyncComponent, ref } from 'vue'
import { ArrowDownWideNarrowIcon } from '@lucide/vue'
import { ENDFIELD_GUIDE_LINKS, ENDFIELD_GUIDE_NOTE } from '../../../endfield-guide-links.js'
import { hasTemplateIds, phaseParts, rarityParts, selectOperators } from '../../../endfield-reports.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import RoleCard from '@/components/RoleCard.vue'
import RoleStar from '@/components/RoleStar.vue'
import RoleTools from '@/components/RoleTools.vue'
import StarFilter from '@/components/StarFilter.vue'
import { NO_STARS, starredFirst, useFavorites } from '../favorites.js'
import Figures from './Figures.vue'
import OperatorSheet from './OperatorSheet.vue'
import ProfileGate from './ProfileGate.vue'
import ShareBar from './ShareBar.vue'
import { artOf } from './art.js'
import { nameOf, rows, shown } from './profile.js'
import { rarityTint } from './rarity.js'
import { useSources } from './sources.js'

// The guides are a large text file, read only by those who open them.
const Guides = defineAsyncComponent(() => import('./Guides.vue'))
const { report, skland, user } = useSources()
// The roster comes from Skland, whichever of the two entries is selected, so the stars belong to that one.
const favorites = useFavorites('endfield', () => skland.value && { user_id: user.value, account_id: skland.value.account.account_id, role_id: skland.value.role }), { ids, error } = favorites
const starred = ref(false), isStarred = operator => ids.value.includes(operator.id)
const summary = computed(() => report.value.training?.summary || {}), operators = computed(() => rows(report.value.training?.items))
const facts = computed(() => [['已记录干员', summary.value.listed_count], ['来源干员数', summary.value.declared_count],
  ['已知等级均值', summary.value.average_level == null ? null : Number(summary.value.average_level.toFixed(1)), summary.value.known_levels == null ? '' : `${summary.value.known_levels} 名有等级记录`], ['最高已知等级', summary.value.max_level]])
const rarityShare = computed(() => rarityParts(summary.value.rarity_counts)), phaseShare = computed(() => phaseParts(summary.value.phase_counts))

const search = ref(''), rarity = ref(''), profession = ref('all'), chosen = ref('')
// Newest first needs the game's own numbers, which many rosters lack.
const newest = computed(() => hasTemplateIds(operators.value)), sort = computed({ get: () => chosen.value || (newest.value ? 'newest' : 'level'), set: value => { chosen.value = value } })
const sorts = computed(() => [...(newest.value ? [['newest', '从新到旧']] : []), ['level', '等级从高到低'], ['rarity', '稀有度从高到低'], ['potential', '潜能从高到低'], ['name', '姓名']])
const rarities = computed(() => [...new Set(operators.value.map(item => item.rarity).filter(value => value != null))].sort((a, b) => b - a).map(value => [String(value), `${value} 星`]))
const professions = computed(() => [...new Set(operators.value.map(item => nameOf(item.profession)).filter(value => value !== '未知'))])
const selected = computed(() => starredFirst(selectOperators(starred.value ? operators.value.filter(isStarred) : operators.value, { search: search.value, rarity: rarity.value, profession: profession.value === 'all' ? '' : profession.value, sort: sort.value }), isStarred))
const filtered = computed(() => !!(starred.value || search.value.trim() || rarity.value || profession.value !== 'all'))
function clear() { search.value = rarity.value = ''; profession.value = 'all'; starred.value = false }

const opened = ref(null), guidesOpen = ref(false)
const open = operator => { if (operator.id) opened.value = operator }
</script>
<template>
  <div class="flex flex-col gap-9">
    <ProfileGate shows="稀有度与精英阶段分布，以及每名干员的等级、配装和技能">
      <section aria-label="全员练度"><h2 class="sr-only">全员练度</h2>
        <RoleTools v-model:search="search" v-model:choice="rarity" label="查找干员" placeholder="输入姓名或编号" choices-label="稀有度" :choices="rarities" :count="filtered ? `筛选出 ${selected.length} 名，共 ${operators.length} 名` : `共 ${operators.length} 名`">
          <Select v-model="profession"><SelectTrigger aria-label="职业"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部职业</SelectItem><SelectItem v-for="value in professions" :key="value" :value="value">{{ value }}</SelectItem></SelectGroup></SelectContent></Select>
          <Select v-model="sort"><SelectTrigger aria-label="排序" class="bg-secondary font-semibold"><ArrowDownWideNarrowIcon aria-hidden="true" /><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="[value, label] in sorts" :key="value" :value="value">{{ label }}</SelectItem></SelectGroup></SelectContent></Select>
          <StarFilter v-model="starred" />
          <Button v-if="filtered" variant="link" class="px-1" @click="clear">清除筛选</Button>
        </RoleTools>
        <Notice v-if="error" tone="warning" class="mb-3">{{ error }}</Notice>
        <p v-if="!selected.length" class="panel text-muted-foreground py-14 text-center">{{ !operators.length ? '还没有干员资料。' : starred && !operators.some(isStarred) ? NO_STARS : '没有匹配的干员，换个姓名或清除筛选。' }}</p>
        <ul v-else aria-label="干员练度，选择一名查看配装" class="grid grid-cols-2 gap-x-2.5 gap-y-3 md:grid-cols-[repeat(auto-fill,minmax(13.625rem,1fr))] md:gap-x-4 md:gap-y-4.5">
          <RoleCard v-for="(operator, index) in selected" :key="operator.id || index" look="plate" :name="shown(operator.name)" :label="`${shown(operator.name)}，查看配装`" :disabled="!operator.id" :candidates="artOf(operator).figure" :faces="artOf(operator).faces" :tint="rarityTint(operator.rarity)" :grade="operator.rarity == null ? '稀有度未知' : `${operator.rarity} 星`" :level="operator.level" :notes="[`精英阶段 ${shown(operator.evolve_phase ?? operator.phase)}，潜能 ${shown(operator.potential)}`]" :gear="`${nameOf(operator.profession)}，${nameOf(operator.property)}`" @open="open(operator)">
            <template v-if="favorites.available && operator.id" #corner><RoleStar :name="shown(operator.name)" :on="isStarred(operator)" @toggle="favorites.toggle(operator.id)" /></template>
          </RoleCard>
        </ul>
        <p v-if="favorites.available" class="text-muted-foreground mt-3 text-[13px]">收藏保存在这个浏览器里，按账号和角色分开。</p>
      </section>
      <Block title="练度分布">
        <Figures :rows="facts" />
        <div v-if="rarityShare.length || phaseShare.length" class="mt-4 grid gap-x-10 gap-y-4 border-t pt-4 md:grid-cols-2"><div v-if="rarityShare.length"><h3 class="text-muted-foreground mb-2 text-[13.5px] font-bold">稀有度</h3><ShareBar :parts="rarityShare" :total="summary.listed_count ?? undefined" label="干员稀有度分布" unit=" 名" /></div><div v-if="phaseShare.length"><h3 class="text-muted-foreground mb-2 text-[13.5px] font-bold">精英阶段</h3><ShareBar rising :parts="phaseShare" :total="summary.listed_count ?? undefined" label="精英阶段分布" unit=" 名" /></div></div>
      </Block>
    </ProfileGate>
    <Block title="干员培养攻略">
      <template #actions><Button size="sm" variant="outline" :aria-expanded="guidesOpen" @click="guidesOpen = !guidesOpen">{{ guidesOpen ? '收起攻略' : '查看攻略' }}</Button></template>
      <Guides v-if="guidesOpen" :operators="skland ? operators : []" />
      <p v-else class="text-muted-foreground">按干员查找配队和武器建议。{{ skland ? '' : '不需要授权也能看，连接森空岛后可以和你的干员对照。' }}</p>
      <div class="mt-4 border-t pt-3"><h3 class="font-medium">外部攻略</h3><ul class="mt-1 flex flex-col gap-1"><li v-for="link in ENDFIELD_GUIDE_LINKS" :key="link.url"><OutLink :href="link.url" class="pointer-coarse:min-h-11 pointer-coarse:items-center" referrerpolicy="no-referrer">{{ link.label }}</OutLink></li></ul><p class="text-muted-foreground mt-1 text-[13px]">{{ ENDFIELD_GUIDE_NOTE }}。</p></div>
    </Block>
    <OperatorSheet :operator="opened" :favorites="favorites" :operators="operators" @close="opened = null" />
  </div>
</template>
