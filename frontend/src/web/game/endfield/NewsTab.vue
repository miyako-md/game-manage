<script setup>
import { computed, onMounted } from 'vue'
import { RefreshCwIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { getPublic, refreshPublic } from '../../../endfield-tools-api.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import ArticleList from '@/components/ArticleList.vue'
import Notice from '@/components/Notice.vue'
import { useGame } from '../use-game.js'
import { readable, useRequest } from './requests.js'

/** Adds the notices of the official site to those of the collection. Administrators can ask the site for new ones. */
const { snapshots, isAdmin, now } = useGame()
const { data, busy, error, load } = useRequest((signal, fresh) => fresh ? refreshPublic(signal) : getPublic(signal))
onMounted(() => load(false))
const site = computed(() => { const news = data.value?.news; return news ? { ...news, payload: news.items, error: error.value || readable(news.error) } : null })
async function refresh() { if (await load(true) && !data.value?.news?.error) toast.success('资讯已刷新') }
</script>
<template>
  <div class="flex flex-col gap-4">
    <Notice v-if="error && !site" title="官网公告读取失败">{{ error }}下面是其他来源的内容。</Notice>
    <ArticleList game="endfield" :snapshots="[site, snapshots.news, snapshots.announcement]" :now="now"><template v-if="isAdmin" #actions><Button size="sm" variant="outline" :disabled="busy" @click="refresh"><Spinner v-if="busy" data-icon="inline-start" /><RefreshCwIcon v-else data-icon="inline-start" />刷新资讯</Button></template></ArticleList>
  </div>
</template>
