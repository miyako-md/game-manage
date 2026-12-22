<script setup>
import { computed, ref, watch } from 'vue'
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
const described = computed(() => page.value.some(item => descriptionOf(kind.value, item)))
function open(item) { opened.value = item; visible.value = true }
</script>
<template>
  <Block title="森空岛图鉴">
    <MissingSource v-if="!skland" need="skland" shows="干员、武器、装备、战术物品和养成材料的资料" />
    <template v-else>
      <div class="flex flex-wrap items-center gap-2"><ToggleGroup :model-value="kind" type="single" variant="outline" class="flex-wrap" aria-label="资料类别" @update:model-value="value => { if (value) kind = value }"><ToggleGroupItem v-for="[id, name] in CATALOGUE_KINDS" :key="id" :value="id" class="px-3">{{ name }}</ToggleGroupItem></ToggleGroup><Button :disabled="busy" @click="load(kind)">查询{{ label }}</Button></div>
      <p v-if="busy" role="status" class="text-muted-foreground flex items-center gap-2 py-4"><Spinner />正在读取{{ label }}资料</p>
      <Notice v-if="problem" class="mt-3" :title="data?.payload ? '资料没有更新，显示上次的内容' : '资料读取失败'">{{ problem }}</Notice><Notice v-else-if="data?.stale" class="mt-3">资料没有更新，显示上次读取的内容。</Notice>
      <p v-if="data?.supported === false" class="text-muted-foreground py-4">这类资料暂时无法读取。</p>
      <template v-else-if="data?.payload">
        <Input v-model="query" type="search" class="my-3 w-full sm:w-64" aria-label="筛选资料" placeholder="输入名称或编号" />
        <p v-if="!found.length" class="text-muted-foreground border-t py-4">没有匹配的资料。</p>
        <table v-else class="w-full"><caption class="sr-only">{{ label }}资料</caption><thead class="text-muted-foreground text-left text-[13px]"><tr class="border-y"><th scope="col" class="py-1.5 font-normal">名称</th><th scope="col" class="px-2 py-1.5 font-normal max-sm:hidden">分类</th><th v-if="described" scope="col" class="px-2 py-1.5 font-normal max-md:hidden">说明</th></tr></thead>
          <tbody><tr v-for="(item, index) in page" :key="item.id || index" class="hover:bg-muted/60 cursor-pointer border-b" @click="open(item)"><th scope="row" class="py-2 pr-2 text-left font-normal"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" @click.stop="open(item)">{{ shown(item.name) }}</button><p class="text-muted-foreground text-[13px] sm:hidden">{{ summaryOf(kind, item) || '资料待补充' }}</p></th><td class="px-2 max-sm:hidden">{{ summaryOf(kind, item) || '资料待补充' }}</td><td v-if="described" class="text-muted-foreground w-1/2 px-2 max-md:hidden"><span class="line-clamp-1 [overflow-wrap:anywhere]">{{ descriptionOf(kind, item) }}</span></td></tr></tbody></table>
        <Pager :offset="offset" :size="PAGE" :total="found.length" @turn="value => offset = value" />
      </template>
      <p v-else-if="!busy && !problem" class="text-muted-foreground mt-3">选择类别后点“查询”，再按名称或编号筛选。</p>
    </template>
    <Sheet v-model:open="visible"><SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md"><template v-if="opened">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl [overflow-wrap:anywhere]">{{ shown(opened.name) }}</SheetTitle><SheetDescription>{{ summaryOf(kind, opened) || '资料待补充' }}</SheetDescription></SheetHeader>
      <div class="flex-1 focus-visible:ring-ring/50 overflow-y-auto overscroll-contain px-5 py-5 outline-none focus-visible:ring-3 focus-visible:ring-inset" tabindex="0" role="region" aria-label="资料详情"><dl><div v-for="[name, value] in detailsOf(kind, opened)" :key="name" class="border-b py-2.5"><dt class="text-muted-foreground text-[13px]">{{ name }}</dt><dd class="whitespace-pre-line [overflow-wrap:anywhere]">{{ shown(value) }}</dd></div></dl><OutLink href="https://wiki.skland.com/endfield" class="mt-4">打开官方百科</OutLink></div>
    </template></SheetContent></Sheet>
  </Block>
</template>
