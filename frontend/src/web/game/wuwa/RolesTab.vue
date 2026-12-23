<script setup>
import { computed, ref, watch } from 'vue'
import { ArrowDownWideNarrowIcon, BookOpenIcon } from '@lucide/vue'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { attributeSplit, levelBands, rosterSummary } from '../../../wuwa-charts.js'
import { value } from '../../../wuwa-display.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import DataState from '@/components/DataState.vue'
import Notice from '@/components/Notice.vue'
import RoleCard from '@/components/RoleCard.vue'
import RoleStar from '@/components/RoleStar.vue'
import RoleTools from '@/components/RoleTools.vue'
import StarFilter from '@/components/StarFilter.vue'
import { readAt } from '@/app/format.js'
import { tintOf, wuwaArt } from '@/app/art.js'
import { NO_STARS, starredFirst, useFavorites } from '../favorites.js'
import GuideBrowser from './GuideBrowser.vue'
import RoleSheet from './RoleSheet.vue'
import ShareBars from './ShareBars.vue'
import { useWuwa } from './data.js'
import { SORTS, choicesOf, filterRoles, portraitOf, skillTotal, starId } from './roles.js'

const { snaps, roles, accountKey, scope, now } = useWuwa()
const favorites = useFavorites('wuthering_waves', () => scope.value), { ids, error } = favorites, starred = ref(false), isStarred = role => ids.value.includes(starId(role))
const search = ref(''), attribute = ref(''), weapon = ref('all'), rarity = ref('all'), sort = ref('newest')
const pick = choice => choice.value === 'all' ? '' : choice.value
const shown = computed(() => starredFirst(filterRoles(starred.value ? roles.value.filter(isStarred) : roles.value, { search: search.value, attribute: attribute.value, weapon: pick(weapon), rarity: pick(rarity), sort: sort.value }), isStarred))
const filtered = computed(() => !!(starred.value || search.value || attribute.value || pick(weapon) || pick(rarity)))
function clear() { search.value = attribute.value = ''; weapon.value = rarity.value = 'all'; starred.value = false }
const attributes = computed(() => choicesOf(roles.value, 'attribute').map(item => [item, item, tintOf(item)]))
const filters = computed(() => [{ label: '武器类型', all: '全部武器', state: weapon, options: choicesOf(roles.value, 'weapon').map(item => [item, item]) },
  { label: '稀有度', all: '全部星级', state: rarity, options: choicesOf(roles.value, 'star_level').sort((a, b) => b - a).map(item => [String(item), `${item} 星`]) }])
const summary = computed(() => rosterSummary(roles.value))
const facts = computed(() => `已记录 ${summary.value.total} 位，5 星 ${summary.value.five} 位，4 星 ${summary.value.four} 位，满级 ${summary.value.maxLevel} 位，满链 ${summary.value.fullChain} 位。读取于${readAt(snaps.value.roles.fetched_at, now.value)}。`)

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
    <section aria-label="角色"><h2 class="sr-only">角色</h2>
      <RoleTools v-model:search="search" v-model:choice="attribute" label="搜索角色" placeholder="名称、别名或拼音" choices-label="属性" :choices="attributes" :count="filtered ? `筛选出 ${shown.length} 位，共 ${roles.length} 位` : `共 ${roles.length} 位`">
        <Select v-for="filter in filters" :key="filter.label" v-model="filter.state.value"><SelectTrigger :aria-label="filter.label"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">{{ filter.all }}</SelectItem><SelectItem v-for="[id, label] in filter.options" :key="id" :value="id">{{ label }}</SelectItem></SelectGroup></SelectContent></Select>
        <Select v-model="sort"><SelectTrigger aria-label="排序" class="bg-secondary font-semibold"><ArrowDownWideNarrowIcon aria-hidden="true" /><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="[id, label] in SORTS" :key="id" :value="id">{{ label }}</SelectItem></SelectGroup></SelectContent></Select>
        <StarFilter v-model="starred" />
        <Button v-if="filtered" variant="link" class="px-1" @click="clear">清除筛选</Button>
        <Button variant="ghost" class="px-3" @click="browsing = true"><BookOpenIcon data-icon="inline-start" />公开攻略</Button>
      </RoleTools>
      <Notice v-if="error" tone="warning" class="mb-3">{{ error }}</Notice>
      <p v-if="!shown.length" class="panel text-muted-foreground py-14 text-center">{{ starred && !roles.some(isStarred) ? NO_STARS : '没有符合条件的角色，换个名称或清除筛选。' }}</p>
      <ul v-else aria-label="角色列表，点名称查看详情" class="grid grid-cols-2 gap-x-2.5 gap-y-3 md:grid-cols-[repeat(auto-fill,minmax(14.125rem,1fr))] md:gap-x-4 md:gap-y-4.5">
        <RoleCard v-for="role in shown" :key="role.role_id" :name="role.name || `角色 ${role.role_id}`" :candidates="[wuwaArt(role.name)]" :faces="portraitOf(role)" :backdrop="wuwaArt(role.name, 'smoke')" :tint="tintOf(role.attribute)" :tag="role.attribute || ''" :grade="role.star_level == null ? '星级未知' : `${role.star_level} 星`" :level="role.level" :notes="[`共鸣链 ${value(role.chain)}`]" :gear="[role.weapon, `技能共 ${value(skillTotal(role))} 级`].filter(Boolean).join('，')" @open="selected = role">
          <template v-if="favorites.available && starId(role)" #corner><RoleStar :name="role.name || `角色 ${role.role_id}`" :on="isStarred(role)" @toggle="favorites.toggle(starId(role))" /></template>
        </RoleCard>
      </ul>
    </section>
    <div class="mt-9 flex flex-col gap-4">
      <div class="grid gap-x-7 gap-y-6 md:grid-cols-2">
        <Block title="属性分布" :note="unknown('attribute')"><ShareBars v-if="attributeSplit(roles).length" :rows="attributeSplit(roles)" label="各属性的角色数" unit=" 位" /><p v-else class="text-muted-foreground py-4">来源没有提供属性。</p></Block>
        <Block title="等级分布" :note="unknown('level')"><ShareBars v-if="levelBands(roles).length" :rows="levelBands(roles)" label="各等级段的角色数" unit=" 位" /><p v-else class="text-muted-foreground py-4">来源没有提供等级。</p></Block>
      </div>
      <p class="text-muted-foreground text-[13px]">{{ facts }}{{ favorites.available ? '收藏保存在这个浏览器里，按账号和角色分开。' : '' }}</p>
    </div>
    <RoleSheet :role="selected" :favorites="favorites" :roles="guideRoles" :account-key="accountKey" :now="now" @guide="value => readingGuide = value" @close="selected = null" />
    <GuideBrowser v-model:open="browsing" :roles="guideRoles" @role="openOwn" />
  </DataState>
</template>
