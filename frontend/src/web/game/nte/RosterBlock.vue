<script setup>
import { computed, ref } from 'vue'
import { ArrowDownIcon, ArrowUpIcon, StarIcon, XIcon } from '@lucide/vue'
import { filterRoles, roleId } from '../../../nte-roles.js'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import Choice from './Choice.vue'
import Part from './Part.vue'
import RosterCharts from './RosterCharts.vue'
import { nteNamedIcon } from '../../../nte-icons.js'
import RoleCard from '@/components/RoleCard.vue'
import { nteArt, tintOf } from '@/app/art.js'
import { list, options, roleKey, rolePictures, show } from './model.js'

const props = defineProps({ roles: { type: Array, required: true }, favorites: { type: Object, required: true }, chosen: { type: Array, required: true }, compared: { type: Array, required: true } })
const emit = defineEmits(['open', 'compare', 'clear', 'show'])
const SORTS = [['newest', '从新到旧'], ['level', '按等级'], ['awaken_level', '按觉醒'], ['mix_level', '按混频'], ['name', '按名称']]
const search = ref(''), quality = ref(''), element = ref(''), starred = ref(false), sort = ref('newest'), direction = ref('desc')
const { ids, error, available } = props.favorites
const filtered = computed(() => !!(search.value.trim() || quality.value || element.value || starred.value))
function clearFilters() { search.value = quality.value = element.value = ''; starred.value = false }
const rows = computed(() => filterRoles(props.roles, { search: search.value, quality: quality.value, element: element.value, favoritesOnly: starred.value, favorites: ids.value, sort: sort.value, direction: direction.value })
  .map(role => ({ role, id: roleId(role), key: roleKey(role, props.roles), name: role.name || '未命名角色' })))
const counted = value => props.roles.filter(role => role.quality === value).length
const isChosen = row => props.chosen.includes(row.key), full = computed(() => props.chosen.length >= 4)
const starTitle = row => !row.id ? '来源没有提供角色编号，不能收藏' : !available ? '没有取得账号身份，不能收藏' : ids.value.includes(row.id) ? '取消收藏' : '收藏'
</script>
<template>
  <Block title="角色练度" plain :note="roles.length ? `${roles.length} 名，S 级 ${counted('S')} 名，A 级 ${counted('A')} 名` : ''">
    <Part cap="roles" name="角色数据" :empty="payload => !list(payload.entries).length" empty-text="还没有角色">
      <div class="flex flex-col">
      <!-- On a phone the list comes first. -->
      <RosterCharts :roles="roles" class="max-md:order-last max-md:mt-6 md:mb-5" />
      <div class="flex flex-wrap items-center gap-2 pb-4">
        <Input v-model="search" type="search" class="w-full sm:w-60" aria-label="搜索角色" placeholder="名称、别名、拼音或首字母" autocomplete="off" />
        <Choice v-model="quality" label="按品质筛选" :options="[['', '全部品质'], ...options(roles, 'quality').map(value => [value, `${value} 级`])]" />
        <Choice v-model="element" label="按元素筛选" :options="[['', '全部元素'], ...options(roles, 'element').map(value => [value, `${value}属性`])]" />
        <Choice v-model="sort" label="排序方式" :options="SORTS" />
        <Button size="sm" variant="outline" :aria-label="direction === 'desc' ? '现在是降序，改为升序' : '现在是升序，改为降序'" @click="direction = direction === 'desc' ? 'asc' : 'desc'"><ArrowDownIcon v-if="direction === 'desc'" data-icon="inline-start" /><ArrowUpIcon v-else data-icon="inline-start" />{{ direction === 'desc' ? '降序' : '升序' }}</Button>
        <Button size="sm" :variant="starred ? 'secondary' : 'ghost'" :aria-pressed="starred" @click="starred = !starred"><StarIcon data-icon="inline-start" :class="starred && 'fill-current'" />只看收藏</Button>
        <Button v-if="filtered" size="sm" variant="link" @click="clearFilters">清除筛选</Button>
        <span class="text-muted-foreground ml-auto text-[13px]" role="status">显示 {{ rows.length }} / {{ roles.length }} 名</span>
      </div>
      <Notice v-if="error" tone="warning" class="mb-3">{{ error }}</Notice>
      <p v-if="!rows.length" class="panel text-muted-foreground py-10 text-center">没有符合筛选的角色。</p>
      <ul v-else aria-label="我的角色" class="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:gap-4 xl:grid-cols-4">
        <RoleCard v-for="row in rows" :key="row.key" :name="row.name" :label="`查看 ${row.name} 的面板`" :candidates="[nteArt(row.name), ...rolePictures(row.role)]" :tint="tintOf(row.role.element)" :tag="[row.role.quality && `${row.role.quality} 级`, row.role.element].filter(Boolean).join(' · ') || '属性未提供'" :level="row.role.level" :notes="[`觉醒 ${show(row.role.awaken_level)}，混频 ${show(row.role.mix_level)}`]" :gear="row.role.weapon ? `${show(row.role.weapon.name)}，${show(row.role.weapon.level)} 级` : '弧盘未提供'" :gear-icon="[nteNamedIcon('weapons', row.role.weapon?.name)].filter(Boolean)" :chosen="isChosen(row)" @open="emit('open', row.role)">
          <template #corner><button type="button" class="focus-visible:ring-ring/50 grid size-10 place-items-center rounded-full outline-none focus-visible:ring-3 disabled:opacity-40 pointer-coarse:size-11" :aria-label="`${ids.includes(row.id) ? '取消收藏' : '收藏'} ${row.name}`" :aria-pressed="ids.includes(row.id)" :disabled="!available || !row.id" :title="starTitle(row)" @click="favorites.toggle(row.id)"><StarIcon class="size-5 drop-shadow-[0_1px_3px_#000]" :class="ids.includes(row.id) && 'fill-[#ffd34a] text-[#ffd34a]'" /></button></template>
          <template #actions><div class="relative z-10 mt-1.5 -mb-1 flex items-center justify-between text-[13px]"><Button size="sm" variant="ghost" class="-ml-2 px-2 text-white hover:bg-white/15 hover:text-white" :disabled="!row.id" :aria-label="`${row.name} 的攻略`" @click="emit('open', row.role, 'guide')">攻略</Button><label class="flex min-h-8 cursor-pointer items-center gap-2 pointer-coarse:min-h-11"><Checkbox class="border-white/50" :model-value="isChosen(row)" :disabled="full && !isChosen(row)" :aria-label="`对比 ${row.name}`" @update:model-value="emit('compare', row.role)" /><span aria-hidden="true">对比</span></label></div></template>
        </RoleCard>
      </ul>
      <p class="text-muted-foreground mt-2 text-[13px]">{{ available ? '收藏保存在这个浏览器里，按账号和角色分开。' : '没有取得账号身份，暂时不能收藏。' }}“从新到旧”按角色编号估计。</p>
      <div v-if="chosen.length" class="panel sticky bottom-24 z-20 mt-3 flex flex-wrap items-center gap-2 px-3.5 py-2.5 md:bottom-4" role="group" aria-label="角色对比">
        <p class="mr-1" role="status"><b class="font-semibold">对比 {{ chosen.length }} / 4</b><span v-if="chosen.length < 2" class="text-muted-foreground">，至少选 2 名，切换筛选不影响已选的角色</span></p>
        <Button v-for="role in compared" :key="roleKey(role, roles)" size="sm" variant="secondary" :aria-label="`移出对比 ${role.name || '未命名角色'}`" @click="emit('compare', role)">{{ role.name || '未命名角色' }}<XIcon data-icon="inline-end" /></Button>
        <div class="ml-auto flex gap-2"><Button size="sm" variant="ghost" @click="emit('clear')">清空</Button><Button size="sm" :disabled="chosen.length < 2" @click="emit('show')">查看对比</Button></div>
      </div>
      </div>
    </Part>
  </Block>
</template>
