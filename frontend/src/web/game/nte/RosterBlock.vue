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
import Thumb from './Thumb.vue'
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
  <Block title="角色练度" :note="roles.length ? `${roles.length} 名，S 级 ${counted('S')} 名，A 级 ${counted('A')} 名` : ''">
    <Part cap="roles" name="角色数据" :empty="payload => !list(payload.entries).length" empty-text="还没有角色">
      <div class="flex flex-col">
      <!-- On a phone the list comes first. -->
      <RosterCharts :roles="roles" class="max-md:order-last max-md:mt-6 md:mb-5" />
      <div class="flex flex-wrap items-center gap-2 pb-3">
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
      <p v-if="!rows.length" class="text-muted-foreground border-y py-8 text-center">没有符合筛选的角色。</p>
      <table v-else class="w-full"><caption class="sr-only">我的角色</caption>
        <thead class="text-muted-foreground text-left text-[13px]"><tr class="border-y"><th scope="col" class="w-9 py-1.5 font-normal"><span class="sr-only">收藏</span></th><th scope="col" class="font-normal">角色</th><th scope="col" class="w-14 text-right font-normal">等级</th><th scope="col" class="w-14 text-right font-normal max-sm:hidden">觉醒</th><th scope="col" class="w-14 text-right font-normal max-sm:hidden">混频</th><th scope="col" class="w-52 pl-8 font-normal max-lg:hidden">弧盘</th><th scope="col" class="w-40 font-normal max-xl:hidden">套装</th><th scope="col" class="w-16 font-normal max-sm:hidden"><span class="sr-only">攻略</span></th><th scope="col" class="w-12 text-center font-normal">对比</th></tr></thead>
        <tbody><tr v-for="row in rows" :key="row.key" class="hover:bg-muted/60 cursor-pointer border-b" :class="isChosen(row) && 'bg-muted/60'" @click="emit('open', row.role)">
          <td @click.stop><button type="button" class="focus-visible:ring-ring/50 text-muted-foreground hover:text-foreground flex h-12 w-9 items-center rounded-sm outline-none focus-visible:ring-3 disabled:opacity-40 pointer-coarse:w-11" :aria-label="`${ids.includes(row.id) ? '取消收藏' : '收藏'} ${row.name}`" :aria-pressed="ids.includes(row.id)" :disabled="!available || !row.id" :title="starTitle(row)" @click="favorites.toggle(row.id)"><StarIcon class="size-4" :class="ids.includes(row.id) && 'fill-(--line) text-(--line)'" /></button></td>
          <th scope="row" class="py-1.5 pr-2 text-left font-normal"><div class="flex items-center gap-3"><Thumb :candidates="rolePictures(row.role)" :name="row.name" /><div class="min-w-0"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" :aria-label="`查看 ${row.name} 的面板`" @click.stop="emit('open', row.role)">{{ row.name }}</button><p class="text-muted-foreground text-[13px]">{{ show(row.role.quality) }}{{ row.role.quality ? ' 级' : '品质' }} · {{ show(row.role.element) }}{{ row.role.element ? '' : '元素' }}<span class="sm:hidden"> · 觉醒 {{ show(row.role.awaken_level) }} · 混频 {{ show(row.role.mix_level) }}</span></p></div></div></th>
          <td class="text-right" :class="row.role.level == null ? 'text-muted-foreground' : 'text-base font-semibold'">{{ show(row.role.level) }}</td>
          <td v-for="field in ['awaken_level', 'mix_level']" :key="field" class="text-right max-sm:hidden" :class="row.role[field] == null && 'text-muted-foreground'">{{ show(row.role[field]) }}</td>
          <td class="pl-8 max-lg:hidden"><template v-if="row.role.weapon">{{ show(row.role.weapon.name) }}<span class="text-muted-foreground block text-[13px]">{{ show(row.role.weapon.level) }} 级</span></template><span v-else class="text-muted-foreground">未提供</span></td>
          <td class="max-xl:hidden" :class="!row.role.suit?.name && 'text-muted-foreground'">{{ row.role.suit?.name || '未提供' }}</td>
          <td class="max-sm:hidden" @click.stop><Button size="sm" variant="ghost" :disabled="!row.id" :aria-label="`${row.name} 的攻略`" @click="emit('open', row.role, 'guide')">攻略</Button></td>
          <td class="text-center" @click.stop><label class="flex h-12 items-center justify-center"><Checkbox :model-value="isChosen(row)" :disabled="full && !isChosen(row)" :aria-label="`对比 ${row.name}`" @update:model-value="emit('compare', row.role)" /></label></td>
        </tr></tbody>
      </table>
      <p class="text-muted-foreground mt-2 text-[13px]">{{ available ? '收藏保存在这个浏览器里，按账号和角色分开。' : '没有取得账号身份，暂时不能收藏。' }}“从新到旧”按角色编号估计。</p>
      <div v-if="chosen.length" class="bg-card sticky bottom-20 z-10 mt-3 flex flex-wrap items-center gap-2 rounded-lg border px-3.5 py-2.5 md:bottom-4" role="group" aria-label="角色对比">
        <p class="mr-1" role="status"><b class="font-semibold">对比 {{ chosen.length }} / 4</b><span v-if="chosen.length < 2" class="text-muted-foreground">，至少选 2 名，切换筛选不影响已选的角色</span></p>
        <Button v-for="role in compared" :key="roleKey(role, roles)" size="sm" variant="secondary" :aria-label="`移出对比 ${role.name || '未命名角色'}`" @click="emit('compare', role)">{{ role.name || '未命名角色' }}<XIcon data-icon="inline-end" /></Button>
        <div class="ml-auto flex gap-2"><Button size="sm" variant="ghost" @click="emit('clear')">清空</Button><Button size="sm" :disabled="chosen.length < 2" @click="emit('show')">查看对比</Button></div>
      </div>
      </div>
    </Part>
  </Block>
</template>
