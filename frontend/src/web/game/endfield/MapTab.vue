<script setup>
import { computed, onMounted } from 'vue'
import { getPublic, safeExternalUrl } from '../../../endfield-tools-api.js'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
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
  <div class="flex flex-col gap-8">
    <SourceNote :uses="['skland']" />
    <MapSearch />
    <Catalogue />
    <Block title="官方百科与养成工具">
      <Notice v-if="error" title="没有取得官方入口">{{ error }}</Notice>
      <p v-else-if="!tools.length" class="text-muted-foreground" role="status">{{ busy ? '正在读取官方入口' : '还没有官方入口。' }}</p>
      <ul v-else class="grid gap-x-10 sm:grid-cols-2"><li v-for="tool in tools" :key="tool.id" class="border-b py-2.5"><OutLink :href="safeExternalUrl(tool.url)" class="font-medium">{{ tool.name }}</OutLink><p class="text-muted-foreground text-[13px]">{{ tool.description }}{{ tool.status === 'unavailable' ? '。请前往官网查看' : '' }}</p></li></ul>
    </Block>
  </div>
</template>
