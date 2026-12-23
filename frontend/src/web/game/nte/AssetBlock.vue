<script setup>
import { computed, ref } from 'vue'
import { gauge } from '../../../nte-charts.js'
import { nteAssetImage } from '../../../nte-artwork.js'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import Block from '@/components/Block.vue'
import Meter from '@/components/Meter.vue'
import { useGame } from '../use-game.js'
import AssetSheet from './AssetSheet.vue'
import Choice from './Choice.vue'
import Part from './Part.vue'
import Thumb from './Thumb.vue'
import { OWNERSHIP, filterEntries, list, ownedText, residentsOf, show, statText } from './model.js'

/** Houses or vehicles: what is owned, and a row for each. Unknown ownership is its own state, not 未拥有. */
const props = defineProps({ cap: { type: String, required: true } })
const { snapshots } = useGame()
const houses = props.cap === 'realestate', name = houses ? '房产' : '载具'
const data = computed(() => snapshots.value[props.cap]?.payload || {}), entries = computed(() => list(data.value.entries)), roles = computed(() => list(snapshots.value.roles?.payload?.entries))
const owned = computed(() => gauge(data.value.owned_count, data.value.total))
const search = ref(''), ownership = ref('all'), opened = ref(null)
const rows = computed(() => filterEntries(entries.value, { search: search.value, ownership: ownership.value, roles: roles.value }))
const shownOff = entry => !houses && data.value.show_id != null && String(entry.id) === String(data.value.show_id)
const title = entry => entry.name || `未命名${name}`
const furniture = entry => { const all = list(entry.furniture), have = all.filter(item => item.owned === true).length, unknown = all.some(item => item.owned == null); return all.length ? `家具 ${unknown ? '≥' : ''}${have} / ${all.length}` : '家具未提供' }
const summary = entry => houses ? [residentsOf(entry, roles.value).map(row => row.name).join('、') || '入住角色未提供', furniture(entry)].join('，') : list(entry.base).slice(0, 3).map(stat => `${stat.name || '未命名属性'} ${statText(stat)}`).join('，') || '没有提供属性'
</script>
<template>
  <Block :title="name" note="塔吉多上已登录角色的资料">
    <Part :cap="cap" :name="`${name}数据`" :empty="payload => payload.owned_count == null && !list(payload.entries).length">
      <div class="grid items-end gap-x-10 gap-y-3 pb-4 sm:grid-cols-2"><div><p><b class="text-3xl font-semibold">{{ show(owned.current) }}</b><span class="text-muted-foreground"> / {{ show(owned.total) }} 已拥有</span></p><Meter class="mt-2" game="nte" :label="`拥有的${name}`" :value="owned.current" :max="owned.total" /></div><p v-if="data.show_name || data.show_id">正在展示：<b class="font-medium">{{ data.show_name || data.show_id }}</b></p></div>
      <template v-if="entries.length">
        <div class="flex flex-wrap items-center gap-2 pb-3"><Input v-model="search" type="search" class="w-full sm:w-60" :aria-label="`搜索${name}`" :placeholder="houses ? '名称、入住角色或家具' : '载具名称'" autocomplete="off" /><Choice v-model="ownership" :label="`按拥有状态筛选${name}`" :options="OWNERSHIP" /><span class="text-muted-foreground ml-auto text-[13px]" role="status">显示 {{ rows.length }} / {{ entries.length }} 项</span></div>
        <p v-if="!rows.length" class="text-muted-foreground border-y py-8 text-center">没有符合筛选的{{ name }}。</p>
        <ul v-else class="grid grid-cols-2 gap-2.5 md:gap-4 lg:grid-cols-3"><li v-for="(entry, index) in rows" :key="`${entry.id}-${index}`" class="flex"><button type="button" class="bg-background hover:border-(--line) focus-visible:ring-ring/50 flex w-full flex-col overflow-hidden rounded-lg border text-left outline-none focus-visible:ring-3" @click="opened = entry"><Thumb :candidates="[nteAssetImage(cap, entry.id)]" :name="title(entry)" class="aspect-[16/10] h-auto w-full rounded-none text-3xl" :class="entry.owned !== true && 'opacity-55 grayscale'" /><span class="min-w-0 flex-1 px-3.5 pt-2.5"><span class="flex flex-wrap items-center gap-x-2 font-medium [overflow-wrap:anywhere]">{{ title(entry) }}<Badge v-if="shownOff(entry)" variant="secondary">展示中</Badge></span><span class="text-muted-foreground line-clamp-2 text-[13px]">{{ summary(entry) }}</span></span><span class="shrink-0 px-3.5 pt-1.5 pb-3 text-[13px]" :class="entry.owned === true ? 'font-medium' : 'text-muted-foreground'">{{ ownedText(entry.owned) }}</span></button></li></ul>
      </template>
      <p v-else class="text-muted-foreground border-y py-4">来源没有提供{{ name }}明细。</p>
    </Part>
    <AssetSheet :cap="cap" :entry="opened" :roles="roles" @close="opened = null" />
  </Block>
</template>
