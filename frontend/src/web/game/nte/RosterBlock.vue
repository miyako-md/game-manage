<script setup>
import { computed, ref } from 'vue'
import { ArrowDownIcon, ArrowDownWideNarrowIcon, ArrowLeftRightIcon, ArrowUpIcon, BookOpenIcon, CheckIcon, StarIcon, XIcon } from '@lucide/vue'
import { filterRoles, roleId } from '../../../nte-roles.js'
import { nteNamedIcon } from '../../../nte-icons.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import RoleCard from '@/components/RoleCard.vue'
import RoleTools from '@/components/RoleTools.vue'
import { nteArt, tintOf } from '@/app/art.js'
import Choice from './Choice.vue'
import Part from './Part.vue'
import RosterCharts from './RosterCharts.vue'
import { list, options, roleKey, rolePictures, show } from './model.js'
import { cityOf } from './role-art.js'

/** The roster. While `choosing`, a card is a choice for the comparison instead of the way to its panel. */
const props = defineProps({ roles: { type: Array, required: true }, favorites: { type: Object, required: true }, choosing: Boolean, chosen: { type: Array, required: true }, compared: { type: Array, required: true } })
const emit = defineEmits(['open', 'choose', 'compare', 'show', 'guides'])
const SORTS = [['newest', '从新到旧'], ['level', '按等级'], ['awaken_level', '按觉醒'], ['mix_level', '按混频'], ['name', '按名称']]
const search = ref(''), quality = ref(''), element = ref(''), starred = ref(false), sort = ref('newest'), direction = ref('desc')
const { ids, error, available } = props.favorites
const filtered = computed(() => !!(search.value.trim() || quality.value || element.value || starred.value))
function clearFilters() { search.value = quality.value = element.value = ''; starred.value = false }
const rows = computed(() => filterRoles(props.roles, { search: search.value, quality: quality.value, element: element.value, favoritesOnly: starred.value, favorites: ids.value, sort: sort.value, direction: direction.value })
  .map(role => ({ role, id: roleId(role), key: roleKey(role, props.roles), name: role.name || '未命名角色' })))
const elements = computed(() => options(props.roles, 'element').map(value => [value, value, tintOf(value)]))
const counted = value => props.roles.filter(role => role.quality === value).length
const isChosen = row => props.chosen.includes(row.key), full = computed(() => props.chosen.length >= 4)
const starTitle = row => !row.id ? '来源没有提供角色编号，不能收藏' : !available ? '没有取得账号身份，不能收藏' : ids.value.includes(row.id) ? '取消收藏' : '收藏'
const press = row => props.choosing ? emit('compare', row.role) : emit('open', row.role)
const ROUND = 'focus-visible:ring-ring/60 grid size-10 place-items-center rounded-full border outline-none transition focus-visible:ring-3 disabled:opacity-40', GLASS = 'border-white/15 bg-black/45 backdrop-blur-sm hover:bg-black/70'
</script>
<template>
  <section aria-label="角色练度"><h2 class="sr-only">角色练度</h2>
    <Part cap="roles" name="角色数据" :empty="payload => !list(payload.entries).length" empty-text="还没有角色">
      <RoleTools v-model:search="search" v-model:choice="element" label="搜索角色" placeholder="名称、别名或拼音" choices-label="按元素筛选" :choices="elements" :count="filtered ? `筛选出 ${rows.length} 名，共 ${roles.length} 名` : `共 ${roles.length} 名`">
        <Choice v-model="quality" size="default" label="按品质筛选" :options="[['', '全部品质'], ...options(roles, 'quality').map(value => [value, `${value} 级`])]" />
        <div class="flex"><Select v-model="sort"><SelectTrigger aria-label="排序方式" class="bg-secondary rounded-r-none font-semibold"><ArrowDownWideNarrowIcon aria-hidden="true" /><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="[value, text] in SORTS" :key="value" :value="value">{{ text }}</SelectItem></SelectGroup></SelectContent></Select>
          <Button variant="secondary" size="icon" class="border-border size-10.5 rounded-l-none border-l-0" :aria-label="direction === 'desc' ? '现在是降序，改为升序' : '现在是升序，改为降序'" @click="direction = direction === 'desc' ? 'asc' : 'desc'"><ArrowDownIcon v-if="direction === 'desc'" /><ArrowUpIcon v-else /></Button></div>
        <Button variant="outline" size="icon" class="size-10.5" aria-label="只看收藏" title="只看收藏" :aria-pressed="starred" @click="starred = !starred"><StarIcon :class="starred && 'fill-[#eab308] text-[#eab308]'" /></Button>
        <Button variant="outline" class="h-10.5 aria-pressed:border-(--line) aria-pressed:text-(--line-text)" :aria-pressed="choosing" @click="emit('choose', !choosing)"><ArrowLeftRightIcon data-icon="inline-start" />对比</Button>
        <Button v-if="filtered" variant="link" class="px-1" @click="clearFilters">清除筛选</Button>
        <Button variant="ghost" class="px-3" @click="emit('guides')"><BookOpenIcon data-icon="inline-start" />角色攻略</Button>
      </RoleTools>
      <Notice v-if="error" tone="warning" class="mb-3">{{ error }}</Notice>
      <p v-if="!rows.length" class="panel text-muted-foreground py-14 text-center">没有符合筛选的角色。</p>
      <ul v-else aria-label="我的角色" class="grid grid-cols-2 gap-x-2.5 gap-y-3 md:grid-cols-[repeat(auto-fill,minmax(15.125rem,1fr))] md:gap-x-4 md:gap-y-4.5">
        <RoleCard v-for="row in rows" :key="row.key" look="poster" :name="row.name" :label="choosing ? `对比 ${row.name}` : `查看 ${row.name} 的面板`" :pressed="choosing ? isChosen(row) : undefined" :disabled="choosing && full && !isChosen(row)" :candidates="[nteArt(row.name)]" :faces="rolePictures(row.role)" :backdrop="cityOf(row.name)" :tint="tintOf(row.role.element)" :tag="row.role.element || '元素未知'" :grade="row.role.quality ? `${row.role.quality} 级` : ''" :level="row.role.level" :notes="[`觉醒 ${show(row.role.awaken_level)}，混频 ${show(row.role.mix_level)}`]" :gear="row.role.weapon ? `${show(row.role.weapon.name)}，${show(row.role.weapon.level)} 级` : '弧盘未提供'" :gear-icon="[nteNamedIcon('weapons', row.role.weapon?.name)].filter(Boolean)" @open="press(row)">
          <template #corner>
            <span v-if="choosing" class="pointer-events-none" :class="[ROUND, isChosen(row) ? 'border-transparent bg-(--line) text-(--line-on)' : GLASS]" aria-hidden="true"><CheckIcon v-if="isChosen(row)" class="size-5" /></span>
            <template v-else>
              <button type="button" class="pointer-coarse:size-11" :class="[ROUND, GLASS, ids.includes(row.id) && 'text-[#ffd43b]']" :aria-label="`${ids.includes(row.id) ? '取消收藏' : '收藏'} ${row.name}`" :aria-pressed="ids.includes(row.id)" :disabled="!available || !row.id" :title="starTitle(row)" @click="favorites.toggle(row.id)"><StarIcon class="size-[1.125rem]" :class="ids.includes(row.id) && 'fill-current'" /></button>
              <button v-if="row.id" type="button" class="opacity-0 group-hover/role:opacity-100 focus-visible:opacity-100 pointer-coarse:hidden" :class="[ROUND, GLASS]" :aria-label="`${row.name} 的攻略`" title="攻略" @click="emit('open', row.role, 'guide')"><BookOpenIcon class="size-[1.125rem]" /></button>
            </template>
          </template>
        </RoleCard>
      </ul>
      <div v-if="choosing" class="panel sticky bottom-24 z-20 mt-4 flex flex-wrap items-center gap-2 px-4 py-3 shadow-lg md:bottom-4" role="group" aria-label="角色对比">
        <p class="mr-1" role="status"><b class="font-bold">对比 {{ chosen.length }} / 4</b><span v-if="chosen.length < 2" class="text-muted-foreground">，点角色卡选择，至少 2 名。切换筛选不影响已选的角色</span></p>
        <Button v-for="role in compared" :key="roleKey(role, roles)" size="sm" variant="secondary" :aria-label="`移出对比 ${role.name || '未命名角色'}`" @click="emit('compare', role)">{{ role.name || '未命名角色' }}<XIcon data-icon="inline-end" /></Button>
        <div class="ml-auto flex gap-2"><Button size="sm" variant="ghost" @click="emit('choose', false)">退出对比</Button><Button size="sm" class="bg-(--line) text-(--line-on) hover:bg-(--line)/85" :disabled="chosen.length < 2" @click="emit('show')">查看对比</Button></div>
      </div>
      <Block title="练度分布" class="mt-9" :note="`${roles.length} 名，S 级 ${counted('S')} 名，A 级 ${counted('A')} 名`"><RosterCharts :roles="roles" /></Block>
      <p class="text-muted-foreground mt-3 text-[13px]">{{ available ? '收藏保存在这个浏览器里，按账号和角色分开。' : '没有取得账号身份，暂时不能收藏。' }}“从新到旧”按角色编号估计。</p>
    </Part>
  </section>
</template>
