<script setup>
import { computed, onMounted } from 'vue'
import { ExternalLinkIcon } from '@lucide/vue'
import { getPublic, safeExternalUrl } from '../../../endfield-tools-api.js'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import Catalogue from './Catalogue.vue'
import MapSearch from './MapSearch.vue'
import SourceNote from './SourceNote.vue'
import { rows } from './profile.js'
import { useRequest } from './requests.js'

const { data, busy, error, load } = useRequest(signal => getPublic(signal))
onMounted(() => load())
const tools = computed(() => rows(data.value?.tools).filter(item => safeExternalUrl(item.url)))
</script>
<template>
  <div class="flex flex-col gap-10">
    <SourceNote :uses="['skland']" />
    <MapSearch />
    <Catalogue />
    <Block plain title="官方百科与养成工具">
      <Notice v-if="error" title="没有取得官方入口">{{ error }}</Notice>
      <p v-else-if="!tools.length" class="panel text-muted-foreground px-4 py-5" role="status">{{ busy ? '正在读取官方入口' : '还没有官方入口。' }}</p>
      <ul v-else class="grid gap-2.5 sm:grid-cols-2 md:gap-3 xl:grid-cols-4"><li v-for="tool in tools" :key="tool.id" class="flex"><a :href="safeExternalUrl(tool.url)" target="_blank" rel="noopener noreferrer" class="panel group/tool hover:border-(--line)/50 focus-visible:ring-ring/50 flex w-full items-start justify-between gap-3 px-4 py-3.5 outline-none focus-visible:ring-3"><span class="min-w-0"><span class="block leading-snug font-semibold underline-offset-4 [overflow-wrap:anywhere] group-hover/tool:underline">{{ tool.name }}<span class="sr-only">（在新标签页打开）</span></span><span class="text-muted-foreground mt-0.5 block text-[13px]">{{ tool.description }}</span></span><ExternalLinkIcon class="text-muted-foreground mt-1 size-4 shrink-0" aria-hidden="true" /></a></li></ul>
    </Block>
  </div>
</template>
