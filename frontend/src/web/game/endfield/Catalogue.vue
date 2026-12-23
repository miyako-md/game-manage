<script setup>
import { computed, ref, watch } from 'vue'
import { SearchIcon } from '@lucide/vue'
import { getSklandTools } from '../../../endfield-tools-api.js'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import MissingSource from './MissingSource.vue'
import Pager from './Pager.vue'
import { CATALOGUE_KINDS, catalogueRows, descriptionOf, detailsOf, searchRows, summaryOf } from './catalogue.js'
import { shown } from './profile.js'
import { readable, useRequest } from './requests.js'
import { useSources } from './sources.js'

/** Skland's reference lists, read when the reader asks. They need a Skland character but say nothing about it. */
const PAGE = 20
const { skland } = useSources(), kind = ref('characters'), query = ref(''), offset = ref(0), opened = ref(null), visible = ref(false)
const { data, busy, error, load, reset } = useRequest((signal, wanted) => getSklandTools(wanted, signal))
watch(kind, () => { reset(); query.value = ''; offset.value = 0; visible.value = false })
watch(query, () => { offset.value = 0 })
const label = computed(() => CATALOGUE_KINDS.find(([id]) => id === kind.value)[1]), problem = computed(() => error.value || readable(data.value?.error))
const found = computed(() => searchRows(catalogueRows(kind.value, data.value?.payload), query.value)), page = computed(() => found.value.slice(offset.value, offset.value + PAGE))
function open(item) { opened.value = item; visible.value = true }
</script>
<template>
  <Block plain title="森空岛图鉴">
    <MissingSource v-if="!skland" need="skland" shows="干员、武器、装备、战术物品和养成材料的资料" />
    <template v-else>
      <div class="flex flex-wrap items-center gap-2"><ToggleGroup :model-value="kind" type="single" aria-label="资料类别" @update:model-value="value => { if (value) kind = value }"><ToggleGroupItem v-for="[id, name] in CATALOGUE_KINDS" :key="id" :value="id">{{ name }}</ToggleGroupItem></ToggleGroup><Button variant="outline" :disabled="busy" @click="load(kind)"><Spinner v-if="busy" data-icon="inline-start" /><SearchIcon v-else data-icon="inline-start" />查询{{ label }}</Button><Input v-if="data?.payload && data.supported !== false" v-model="query" type="search" class="w-full sm:ml-auto sm:w-56" aria-label="筛选资料" placeholder="名称或编号" autocomplete="off" /></div>
      <p v-if="busy" role="status" class="panel text-muted-foreground mt-4 flex items-center gap-2 px-4 py-5"><Spinner />正在读取{{ label }}资料</p>
      <Notice v-if="problem" class="mt-4" :title="data?.payload ? '资料没有更新，显示上次的内容' : '资料读取失败'">{{ problem }}</Notice><Notice v-else-if="data?.stale" class="mt-4">资料没有更新，显示上次读取的内容。</Notice>
      <p v-if="data?.supported === false" class="panel text-muted-foreground mt-4 px-4 py-5">这类资料暂时无法读取。</p>
      <template v-else-if="data?.payload">
        <p v-if="!found.length" class="panel text-muted-foreground mt-4 px-4 py-5">没有匹配的资料。</p>
        <ul v-else class="mt-4 grid grid-cols-2 gap-2.5 md:grid-cols-3 md:gap-3 xl:grid-cols-4 3xl:grid-cols-6" :aria-label="`${label}资料`">
          <li v-for="(item, index) in page" :key="item.id || index" class="flex"><button type="button" class="panel hover:border-(--line)/50 focus-visible:ring-ring/50 w-full min-w-0 px-3.5 py-3 text-left outline-none focus-visible:ring-3" @click="open(item)"><span class="block leading-snug font-semibold [overflow-wrap:anywhere]">{{ shown(item.name) }}</span><span class="text-muted-foreground mt-0.5 block text-[13px]">{{ summaryOf(kind, item) || '资料待补充' }}</span><span v-if="descriptionOf(kind, item)" class="text-muted-foreground mt-1 line-clamp-1 text-[13px] [overflow-wrap:anywhere]">{{ descriptionOf(kind, item) }}</span></button></li>
        </ul>
        <Pager :offset="offset" :size="PAGE" :total="found.length" @turn="value => offset = value" />
      </template>
      <p v-else-if="!busy && !problem" class="text-muted-foreground mt-3">选好类别后点“查询”，再按名称或编号筛选。</p>
    </template>
    <Sheet v-model:open="visible"><SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md"><template v-if="opened">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="title text-2xl leading-snug [overflow-wrap:anywhere]">{{ shown(opened.name) }}</SheetTitle><SheetDescription>{{ summaryOf(kind, opened) || '资料待补充' }}</SheetDescription></SheetHeader>
      <div class="flex-1 focus-visible:ring-ring/50 overflow-y-auto overscroll-contain px-5 py-5 outline-none focus-visible:ring-3 focus-visible:ring-inset" tabindex="0" role="region" aria-label="资料详情"><dl><div v-for="[name, value] in detailsOf(kind, opened)" :key="name" class="border-b py-2.5"><dt class="text-muted-foreground text-[13px]">{{ name }}</dt><dd class="whitespace-pre-line [overflow-wrap:anywhere]">{{ shown(value) }}</dd></div></dl><OutLink href="https://wiki.skland.com/endfield" class="mt-4">打开官方百科</OutLink></div>
    </template></SheetContent></Sheet>
  </Block>
</template>
