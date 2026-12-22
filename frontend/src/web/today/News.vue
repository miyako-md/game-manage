<script setup>
import { computed, ref } from 'vue'
import { recentNews } from '../../dashboard.js'
import { prepareArticles } from '../../articles.js'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import ArticleSheet from '@/components/ArticleSheet.vue'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import { until } from '@/app/format.js'

const props = defineProps({ cards: { type: Array, required: true }, snapshots: { type: Object, required: true }, now: { type: Number, required: true }, loading: Boolean })
const game = ref('all'), source = ref('all'), article = ref(null)
const rows = computed(() => recentNews(props.cards, props.snapshots).filter(row => (game.value === 'all' || row.gameId === game.value) && (source.value === 'all' || row.source === source.value)).slice(0, 8))
function read(row) {
  const all = prepareArticles([props.snapshots[row.gameId]?.news, props.snapshots[row.gameId]?.announcement])
  article.value = all.find(item => row.url ? item.links.some(link => link.url === row.url) : item.title === row.title) || null
}
</script>
<template>
  <Block title="公告">
    <template #actions>
      <div class="flex gap-2">
        <Select v-model="game"><SelectTrigger size="sm" aria-label="公告的游戏"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部游戏</SelectItem><SelectItem v-for="card in cards" :key="card.game_id" :value="card.game_id">{{ card.display_name }}</SelectItem></SelectGroup></SelectContent></Select>
        <Select v-model="source"><SelectTrigger size="sm" aria-label="公告的来源"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部来源</SelectItem><SelectItem value="bilibili">B 站官号</SelectItem></SelectGroup></SelectContent></Select>
      </div>
    </template>
    <p v-if="!rows.length" class="text-muted-foreground border-b py-6">{{ loading ? '正在读取' : '没有公告。' }}</p>
    <ul v-else><li v-for="row in rows" :key="`${row.gameId}:${row.url || row.title}`" class="flex gap-2.5 border-b py-2.5 first:pt-1"><LineBadge :game="row.gameId" /><div class="min-w-0"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" @click="read(row)">{{ row.title }}</button><p class="text-muted-foreground text-[13px]">{{ [row.source_name || '来源未提供', row.publishedTime ? until(row.publishedTime, now) : '时间未提供', row.stale && '来源待更新'].filter(Boolean).join(' · ') }}</p></div></li></ul>
    <ArticleSheet :article="article" @close="article = null" />
  </Block>
</template>
