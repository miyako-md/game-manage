<script setup>
import { computed, nextTick, ref } from 'vue'
import { SearchIcon, XIcon } from '@lucide/vue'
import { gauge } from '../../../nte-charts.js'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import Block from '@/components/Block.vue'
import { useGame } from '../use-game.js'
import AssetSheet from './AssetSheet.vue'
import CarGrid from './CarGrid.vue'
import Choice from './Choice.vue'
import Garage from './Garage.vue'
import HouseCards from './HouseCards.vue'
import Part from './Part.vue'
import { ownedFirst } from './assets.js'
import { OWNERSHIP, filterEntries, list, show } from './model.js'

/** Houses or vehicles, as pictures. Unknown ownership is its own state, not 未拥有. The search opens on demand and then shows every match, owned or not. */
const props = defineProps({ cap: { type: String, required: true } })
const { snapshots } = useGame()
const houses = props.cap === 'realestate', name = houses ? '房产' : '载具'
const data = computed(() => snapshots.value[props.cap]?.payload || {}), entries = computed(() => list(data.value.entries)), roles = computed(() => list(snapshots.value.roles?.payload?.entries))
const note = computed(() => { const { current, total } = gauge(data.value.owned_count, data.value.total); return current == null && total == null ? '' : `已拥有 ${show(current)} / ${show(total)}` })
const finding = ref(false), field = ref(null), search = ref(''), ownership = ref('all'), opened = ref(null)
const narrowed = computed(() => finding.value && (search.value.trim() !== '' || ownership.value !== 'all'))
const rows = computed(() => ownedFirst(filterEntries(entries.value, { search: search.value, ownership: ownership.value, roles: roles.value })))
async function find() {
  finding.value = !finding.value; search.value = ''; ownership.value = 'all'
  await nextTick(); field.value?.querySelector('input')?.focus()
}
</script>
<template>
  <Block plain :title="name" :note="note">
    <template v-if="entries.length" #actions><Button size="sm" variant="outline" :aria-expanded="finding" :aria-label="finding ? `收起${name}的查找` : `查找${name}`" @click="find"><XIcon v-if="finding" data-icon="inline-start" /><SearchIcon v-else data-icon="inline-start" />{{ finding ? '收起' : '查找' }}</Button></template>
    <Part :cap="cap" :name="`${name}数据`" :empty="payload => payload.owned_count == null && !list(payload.entries).length">
      <div v-if="finding" ref="field" class="flex flex-wrap items-center gap-2 pb-4"><Input v-model="search" type="search" class="w-full sm:w-64" :aria-label="`搜索${name}`" :placeholder="houses ? '名称、入住角色或家具' : '载具名称'" autocomplete="off" /><Choice v-model="ownership" size="default" :label="`按拥有状态筛选${name}`" :options="OWNERSHIP" /><span class="text-muted-foreground ml-auto text-[13px]" role="status">显示 {{ rows.length }} / {{ entries.length }} 项</span></div>
      <p v-if="!entries.length" class="panel text-muted-foreground px-4 py-5">来源没有提供{{ name }}明细。</p>
      <p v-else-if="narrowed && !rows.length" class="panel text-muted-foreground px-4 py-8 text-center">没有符合筛选的{{ name }}。</p>
      <HouseCards v-else-if="houses" :entries="narrowed ? rows : entries" :roles="roles" @open="entry => opened = entry" />
      <CarGrid v-else-if="narrowed" :entries="rows" :show-id="data.show_id" @open="entry => opened = entry" />
      <Garage v-else :entries="entries" :show-id="data.show_id" :show-name="data.show_name" @open="entry => opened = entry" />
    </Part>
    <AssetSheet :cap="cap" :entry="opened" :roles="roles" :show-id="data.show_id" @close="opened = null" />
  </Block>
</template>
