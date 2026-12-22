<script setup>
import { computed, ref, watch } from 'vue'
import { BookOpenIcon, SearchIcon } from '@lucide/vue'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { attributeSplit, levelBands, rosterSummary } from '../../../wuwa-charts.js'
import { value } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import { InputGroup, InputGroupAddon, InputGroupInput } from '@/components/ui/input-group'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import { readAt } from '@/app/format.js'
import GameIcon from './GameIcon.vue'
import GuideBrowser from './GuideBrowser.vue'
import RoleSheet from './RoleSheet.vue'
import ShareBars from './ShareBars.vue'
import { useWuwa } from './data.js'
import { SORTS, choicesOf, filterRoles, portraitOf, skillTotal, starsText } from './roles.js'

const { snaps, roles, accountKey, now } = useWuwa()
const search = ref(''), attribute = ref('all'), weapon = ref('all'), rarity = ref('all'), sort = ref('newest')
const pick = choice => choice.value === 'all' ? '' : choice.value
const shown = computed(() => filterRoles(roles.value, { search: search.value, attribute: pick(attribute), weapon: pick(weapon), rarity: pick(rarity), sort: sort.value }))
const filtered = computed(() => !!(search.value || pick(attribute) || pick(weapon) || pick(rarity)))
function clear() { search.value = ''; attribute.value = weapon.value = rarity.value = 'all' }
const filters = computed(() => [{ label: '属性', all: '全部属性', state: attribute, options: choicesOf(roles.value, 'attribute').map(item => [item, item]) }, { label: '武器类型', all: '全部武器', state: weapon, options: choicesOf(roles.value, 'weapon').map(item => [item, item]) },
  { label: '稀有度', all: '全部稀有度', state: rarity, options: choicesOf(roles.value, 'star_level').map(item => [String(item), `${item} 星`]) }])
const summary = computed(() => rosterSummary(roles.value))
const facts = computed(() => [['已记录', summary.value.total], ['5 星', summary.value.five], ['4 星', summary.value.four], ['满级', summary.value.maxLevel], ['满链', summary.value.fullChain]])

/** How many roles a distribution leaves out because the source did not say. */
const unknown = key => { const missing = roles.value.filter(role => role[key] == null || role[key] === '').length; return missing ? `${missing} 位未知，没有计入` : '' }
const selected = ref(null), browsing = ref(false), readingGuide = ref(false)
// Guides compare with the weapon each character was last seen with. They stay useful without it.
const observed = ref({}), request = useWuwaRequest(() => accountKey.value, () => { observed.value = {} })
watch([() => browsing.value || readingGuide.value, accountKey, () => snaps.value.roles?.fetched_at], async ([needed, key]) => {
  if (!needed || !key) return
  try { const data = await request.run('history?kind=role_detail&weapons_only=true'); if (data?.weapons) observed.value = data.weapons } catch { /* only a comparison is missing */ }
})
const guideRoles = computed(() => roles.value.map(role => ({ ...role, weapon_name: observed.value[role.role_id] || role.weapon_name })))
function openOwn(role) { browsing.value = false; selected.value = role }
</script>
<template>
  <DataState :snapshot="snaps.roles" name="角色" empty-text="没有角色记录" :now="now">
    <div class="grid items-start gap-8 xl:grid-cols-[minmax(0,1fr)_20rem]">
      <Block title="角色" :note="`读取于 ${readAt(snaps.roles.fetched_at, now)}`">
        <template #actions><Button size="sm" variant="outline" @click="browsing = true"><BookOpenIcon data-icon="inline-start" />公开攻略</Button></template>
        <dl class="flex flex-wrap gap-x-8 gap-y-2 pb-3"><div v-for="[label, number] in facts" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="text-xl font-semibold">{{ number }}</dd></div></dl>
        <div class="flex flex-wrap items-center gap-2 border-y py-2.5" role="search">
          <InputGroup class="h-8 w-full sm:w-56"><InputGroupAddon><SearchIcon aria-hidden="true" /></InputGroupAddon><InputGroupInput v-model="search" type="search" aria-label="搜索角色" placeholder="名称、别名、拼音或首字母" /></InputGroup>
          <Select v-for="filter in filters" :key="filter.label" v-model="filter.state.value"><SelectTrigger size="sm" :aria-label="filter.label"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">{{ filter.all }}</SelectItem><SelectItem v-for="[id, label] in filter.options" :key="id" :value="id">{{ label }}</SelectItem></SelectGroup></SelectContent></Select>
          <Select v-model="sort"><SelectTrigger size="sm" aria-label="排序"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="[id, label] in SORTS" :key="id" :value="id">{{ label }}</SelectItem></SelectGroup></SelectContent></Select>
          <Button v-if="filtered" size="sm" variant="link" @click="clear">清除筛选</Button>
          <span class="text-muted-foreground ml-auto text-[13px]" role="status">{{ filtered ? `筛选出 ${shown.length} 位，共 ${roles.length} 位` : `共 ${roles.length} 位` }}</span>
        </div>
        <p v-if="!shown.length" class="text-muted-foreground border-b py-8 text-center">没有符合条件的角色，换个名称或清除筛选。</p>
        <table v-else class="w-full text-left"><caption class="sr-only">角色列表，点名称查看详情</caption>
          <thead class="text-muted-foreground text-[13px]"><tr class="border-b"><th scope="col" class="py-2 font-normal">角色</th><th scope="col" class="hidden w-20 font-normal sm:table-cell">属性</th><th scope="col" class="hidden w-24 font-normal sm:table-cell">武器类型</th><th scope="col" class="w-16 text-right font-normal">等级</th><th scope="col" class="w-16 text-right font-normal">共鸣链</th><th scope="col" class="hidden w-24 text-right font-normal sm:table-cell">技能总等级</th></tr></thead>
          <tbody><tr v-for="role in shown" :key="role.role_id" class="hover:bg-muted/60 cursor-pointer border-b" @click="selected = role">
            <th scope="row" class="py-2 pr-2 font-normal"><div class="flex items-center gap-3"><GameIcon :name="role.name" :candidates="portraitOf(role)" /><div class="min-w-0"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" @click.stop="selected = role">{{ role.name || `角色 ${role.role_id}` }}</button><p class="text-muted-foreground text-[13px]"><span role="img" :aria-label="`${value(role.star_level)} 星`">{{ starsText(role.star_level) }}</span><span class="sm:hidden">，{{ [role.attribute, role.weapon].filter(Boolean).join(' · ') || '属性未提供' }}</span></p></div></div></th>
            <td class="hidden sm:table-cell" :class="!role.attribute && 'text-muted-foreground'">{{ value(role.attribute) }}</td><td class="hidden sm:table-cell" :class="!role.weapon && 'text-muted-foreground'">{{ value(role.weapon) }}</td>
            <td class="text-right" :class="role.level == null ? 'text-muted-foreground' : 'text-lg font-semibold'">{{ value(role.level) }}</td><td class="text-right" :class="role.chain == null && 'text-muted-foreground'">{{ value(role.chain) }}</td><td class="hidden text-right sm:table-cell" :class="skillTotal(role) == null && 'text-muted-foreground'">{{ value(skillTotal(role)) }}</td>
          </tr></tbody></table>
      </Block>
      <div class="grid gap-8 sm:max-xl:grid-cols-2">
        <Block title="属性分布" :note="unknown('attribute')"><ShareBars v-if="attributeSplit(roles).length" :rows="attributeSplit(roles)" label="各属性的角色数" unit=" 位" /><p v-else class="text-muted-foreground border-b py-4">来源没有提供属性。</p></Block>
        <Block title="等级分布" :note="unknown('level')"><ShareBars v-if="levelBands(roles).length" :rows="levelBands(roles)" label="各等级段的角色数" unit=" 位" /><p v-else class="text-muted-foreground border-b py-4">来源没有提供等级。</p></Block>
      </div>
    </div>
    <RoleSheet :role="selected" :roles="guideRoles" :account-key="accountKey" :now="now" @guide="value => readingGuide = value" @close="selected = null" />
    <GuideBrowser v-model:open="browsing" :roles="guideRoles" @role="openOwn" />
  </DataState>
</template>
