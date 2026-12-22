<script setup>
import { computed, onMounted, ref } from 'vue'
import { getMap, getMapMark, safeExternalUrl } from '../../../endfield-tools-api.js'
import { Button } from '@/components/ui/button'
import { Field, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import Block from '@/components/Block.vue'
import Facts from '@/components/Facts.vue'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import Pager from './Pager.vue'
import { rows, shown, timeOf } from './profile.js'
import { readable, useRequest } from './requests.js'

/** The marks of the official map. Every change of a filter starts at the first page. */
const ANY = 'any', LIMIT = 20
let submitted = ''
const map = ref(''), level = ref(ANY), type = ref(ANY), query = ref(''), offset = ref(0)
const list = useRequest((signal, start) => getMap({ map_id: map.value, level_id: level.value === ANY ? '' : level.value, type_id: type.value === ANY ? '' : type.value, q: submitted, offset: start, limit: LIMIT }, signal))
// The maps and types stay while new marks are read; a failed read never shows the marks of another filter.
const known = ref({ maps: [], categories: [] }), current = computed(() => list.busy.value || list.error.value ? null : list.data.value)
const levels = computed(() => rows(known.value.maps.find(item => String(item.id) === map.value)?.levels)), marks = computed(() => rows(current.value?.marks)), total = computed(() => current.value?.total || 0), size = computed(() => current.value?.limit || LIMIT)
const described = computed(() => marks.value.some(mark => mark.description))
const problem = computed(() => list.error.value || readable(list.data.value?.error))
async function read(start = 0) {
  close(); offset.value = start
  const answer = await list.load(start)
  if (!answer) return
  if (rows(answer.maps).length) known.value = { maps: answer.maps, categories: rows(answer.categories) }
  // Without a map the source sends only the list of maps.
  if (!map.value && known.value.maps.length) { map.value = String(known.value.maps[0].id); read() }
}
onMounted(() => read())
function pickMap(value) { map.value = value; level.value = type.value = ANY; read() }
function search() { submitted = query.value.trim(); read() }

const opened = ref(null), visible = ref(false), detail = useRequest((signal, id) => getMapMark(map.value, id, signal))
function open(mark) { if (!mark.id) return; opened.value = mark; visible.value = true; detail.load(mark.id) }
function close() { visible.value = false; detail.reset() }
const info = computed(() => detail.data.value?.info || null), infoProblem = computed(() => detail.error.value || readable(detail.data.value?.error))
const place = value => [value?.x, value?.y, value?.z].map(shown).join('，')
</script>
<template>
  <Block title="官方地图" :note="current?.fetched_at ? `点位读取于 ${timeOf(current.fetched_at)}` : ''">
    <form class="grid grid-cols-2 items-end gap-3 lg:grid-cols-[1fr_1fr_1fr_1.4fr_auto]" @submit.prevent="search">
      <Field><FieldLabel for="map-id">地图</FieldLabel><Select :model-value="map" @update:model-value="pickMap"><SelectTrigger id="map-id" class="w-full"><SelectValue placeholder="请选择地图" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="item in known.maps" :key="item.id" :value="String(item.id)">{{ item.name }}</SelectItem></SelectGroup></SelectContent></Select></Field>
      <Field><FieldLabel for="map-level">区域</FieldLabel><Select :model-value="level" @update:model-value="value => { level = value; read() }"><SelectTrigger id="map-level" class="w-full"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem :value="ANY">默认区域</SelectItem><SelectItem v-for="item in levels" :key="item.id" :value="String(item.id)">{{ item.name }}</SelectItem></SelectGroup></SelectContent></Select></Field>
      <Field><FieldLabel for="map-type">点位类型</FieldLabel><Select :model-value="type" @update:model-value="value => { type = value; read() }"><SelectTrigger id="map-type" class="w-full"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem :value="ANY">全部类型</SelectItem><SelectItem v-for="item in known.categories" :key="item.id" :value="String(item.id)">{{ item.name }}</SelectItem></SelectGroup></SelectContent></Select></Field>
      <Field><FieldLabel for="map-query">搜索点位</FieldLabel><Input id="map-query" v-model="query" type="search" placeholder="输入名称" /></Field><Button type="submit" :disabled="list.busy.value">搜索</Button>
    </form>
    <Notice v-if="problem" class="mt-3" title="地图读取失败">{{ problem }}</Notice><Notice v-else-if="current?.stale" class="mt-3">点位没有更新，显示上次读取的内容。</Notice>
    <p v-if="list.busy.value" role="status" class="text-muted-foreground flex items-center gap-2 py-6"><Spinner />正在读取点位</p>
    <p v-else-if="current && !marks.length && !problem" class="text-muted-foreground py-6">没有匹配的点位。</p>
    <table v-if="marks.length" class="mt-3 w-full"><caption class="sr-only">地图点位</caption><thead class="text-muted-foreground text-left text-[13px]"><tr class="border-y"><th scope="col" class="py-1.5 font-normal">点位</th><th v-if="described" scope="col" class="px-2 py-1.5 font-normal max-md:hidden">说明</th><th scope="col" class="px-2 py-1.5 font-normal max-sm:hidden">坐标</th></tr></thead>
      <tbody><tr v-for="(mark, index) in marks" :key="mark.id || index" class="border-b" :class="mark.id && 'hover:bg-muted/60 cursor-pointer'" @click="open(mark)"><th scope="row" class="py-2 pr-2 text-left font-normal"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" :disabled="!mark.id" @click.stop="open(mark)">{{ shown(mark.name) }}</button><p class="text-muted-foreground text-[13px] sm:hidden">{{ place(mark) }}</p></th><td v-if="described" class="text-muted-foreground px-2 [overflow-wrap:anywhere] max-md:hidden">{{ mark.description }}</td><td class="px-2 whitespace-nowrap max-sm:hidden">{{ place(mark) }}</td></tr></tbody></table>
    <Pager :offset="offset" :size="size" :total="total" :busy="list.busy.value" @turn="read" />
    <Sheet :open="visible" @update:open="open => { if (!open) close() }"><SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md"><template v-if="opened">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl [overflow-wrap:anywhere]">{{ info?.typeSub?.name || info?.typeMain?.name || shown(opened.name) }}</SheetTitle><SheetDescription>地图点位</SheetDescription></SheetHeader>
      <div class="flex flex-1 flex-col gap-4 overflow-y-auto overscroll-contain px-5 py-5"><p v-if="detail.busy.value" role="status" class="flex items-center gap-2"><Spinner />正在读取点位详情</p><Notice v-if="infoProblem" title="详情读取失败">{{ infoProblem }}</Notice>
        <p v-if="info?.desc || opened.description" class="whitespace-pre-line [overflow-wrap:anywhere]">{{ info?.desc || opened.description }}</p><Facts :rows="[['坐标', place(info?.pos || opened)]]" />
        <p class="flex flex-wrap gap-x-4 gap-y-2"><OutLink v-if="safeExternalUrl(info?.link)" :href="safeExternalUrl(info.link)">{{ info.linkText || '查看官方说明' }}</OutLink><OutLink v-if="safeExternalUrl(opened.url)" :href="safeExternalUrl(opened.url)">打开官方地图</OutLink></p></div>
    </template></SheetContent></Sheet>
  </Block>
</template>
