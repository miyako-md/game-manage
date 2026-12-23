<script setup>
import { computed, onMounted, ref } from 'vue'
import { SearchIcon } from '@lucide/vue'
import { getMap, getMapMark, safeExternalUrl } from '../../../endfield-tools-api.js'
import { Button } from '@/components/ui/button'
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
  <Block plain title="官方地图" :note="current?.fetched_at ? `点位读取于 ${timeOf(current.fetched_at)}` : ''">
    <form class="grid grid-cols-2 gap-2 pb-4 lg:flex" @submit.prevent="search">
      <Select :model-value="map" @update:model-value="pickMap"><SelectTrigger id="map-id" class="w-full lg:w-44" aria-label="地图"><SelectValue placeholder="请选择地图" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="item in known.maps" :key="item.id" :value="String(item.id)">{{ item.name }}</SelectItem></SelectGroup></SelectContent></Select>
      <Select :model-value="level" @update:model-value="value => { level = value; read() }"><SelectTrigger id="map-level" class="w-full lg:w-44" aria-label="区域"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem :value="ANY">默认区域</SelectItem><SelectItem v-for="item in levels" :key="item.id" :value="String(item.id)">{{ item.name }}</SelectItem></SelectGroup></SelectContent></Select>
      <Select :model-value="type" @update:model-value="value => { type = value; read() }"><SelectTrigger id="map-type" class="w-full max-lg:col-span-2 lg:w-48" aria-label="点位类型"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem :value="ANY">全部类型</SelectItem><SelectItem v-for="item in known.categories" :key="item.id" :value="String(item.id)">{{ item.name }}</SelectItem></SelectGroup></SelectContent></Select>
      <div class="col-span-2 flex gap-2 lg:ml-auto"><Input id="map-query" v-model="query" type="search" class="min-w-0 flex-1 lg:w-56" aria-label="搜索点位" placeholder="点位名称" autocomplete="off" /><Button type="submit" variant="outline" :disabled="list.busy.value"><SearchIcon data-icon="inline-start" />搜索</Button></div>
    </form>
    <Notice v-if="problem" title="地图读取失败">{{ problem }}</Notice><Notice v-else-if="current?.stale" class="mb-3">点位没有更新，显示上次读取的内容。</Notice>
    <p v-if="list.busy.value" role="status" class="panel text-muted-foreground flex items-center gap-2 px-4 py-6"><Spinner />正在读取点位</p>
    <p v-else-if="current && !marks.length && !problem" class="panel text-muted-foreground px-4 py-6">没有匹配的点位。</p>
    <ul v-if="marks.length" class="panel grid gap-x-12 px-4 py-1 md:px-5 lg:grid-cols-2" aria-label="地图点位">
      <li v-for="(mark, index) in marks" :key="mark.id || index" class="flex min-w-0 border-b last:border-b-0 lg:nth-last-2:odd:border-b-0">
        <button type="button" class="group/mark focus-visible:ring-ring/50 flex min-h-12 w-full items-center justify-between gap-4 rounded-sm py-2 text-left outline-none focus-visible:ring-3" :disabled="!mark.id" @click="open(mark)">
          <span class="min-w-0"><span class="block leading-snug font-semibold underline-offset-4 [overflow-wrap:anywhere] group-enabled/mark:group-hover/mark:underline">{{ shown(mark.name) }}</span><span v-if="mark.description" class="text-muted-foreground line-clamp-1 text-[13px] [overflow-wrap:anywhere]">{{ mark.description }}</span></span>
          <span class="text-muted-foreground shrink-0 text-[13px]"><span class="sr-only">坐标</span>{{ place(mark) }}</span>
        </button>
      </li>
    </ul>
    <Pager :offset="offset" :size="size" :total="total" :busy="list.busy.value" @turn="read" />
    <Sheet :open="visible" @update:open="open => { if (!open) close() }"><SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md"><template v-if="opened">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="title text-2xl leading-snug [overflow-wrap:anywhere]">{{ info?.typeSub?.name || info?.typeMain?.name || shown(opened.name) }}</SheetTitle><SheetDescription>地图点位</SheetDescription></SheetHeader>
      <div class="flex flex-1 flex-col gap-4 overflow-y-auto overscroll-contain px-5 py-5"><p v-if="detail.busy.value" role="status" class="flex items-center gap-2"><Spinner />正在读取点位详情</p><Notice v-if="infoProblem" title="详情读取失败">{{ infoProblem }}</Notice>
        <p v-if="info?.desc || opened.description" class="whitespace-pre-line [overflow-wrap:anywhere]">{{ info?.desc || opened.description }}</p><Facts :rows="[['坐标', place(info?.pos || opened)]]" />
        <p class="flex flex-wrap gap-x-4 gap-y-2"><OutLink v-if="safeExternalUrl(info?.link)" :href="safeExternalUrl(info.link)">{{ info.linkText || '查看官方说明' }}</OutLink><OutLink v-if="safeExternalUrl(opened.url)" :href="safeExternalUrl(opened.url)">打开官方地图</OutLink></p></div>
    </template></SheetContent></Sheet>
  </Block>
</template>
