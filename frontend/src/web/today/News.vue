<script setup>
import { computed, ref } from 'vue'
import { recentNews } from '../../dashboard.js'
import { prepareArticles } from '../../articles.js'
import { articleArtwork } from '../../game-visuals.js'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import ArticleSheet from '@/components/ArticleSheet.vue'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { until } from '@/app/format.js'

const props = defineProps({ cards: { type: Array, required: true }, snapshots: { type: Object, required: true }, now: { type: Number, required: true }, loading: Boolean })
const game = ref('all'), source = ref('all'), article = ref(null)
const rows = computed(() => recentNews(props.cards, props.snapshots).filter(row => (game.value === 'all' || row.gameId === game.value) && (source.value === 'all' || row.source === source.value)).slice(0, 8))
const articles = computed(() => Object.fromEntries(props.cards.map(card => [card.game_id, prepareArticles([props.snapshots[card.game_id]?.news, props.snapshots[card.game_id]?.announcement])])))
const articleOf = row => (articles.value[row.gameId] || []).find(item => row.url ? item.links.some(link => link.url === row.url) : item.title === row.title) || null
const note = row => [row.source_name || '来源未提供', row.publishedTime ? until(row.publishedTime, props.now) : '时间未提供', row.stale && '来源待更新'].filter(Boolean).join('，')
</script>
<template>
  <Block title="公告" plain>
    <template #actions>
      <div class="flex gap-2">
        <Select v-model="game"><SelectTrigger size="sm" aria-label="公告的游戏"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部游戏</SelectItem><SelectItem v-for="card in cards" :key="card.game_id" :value="card.game_id">{{ card.display_name }}</SelectItem></SelectGroup></SelectContent></Select>
        <Select v-model="source"><SelectTrigger size="sm" aria-label="公告的来源"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部来源</SelectItem><SelectItem value="bilibili">B 站官号</SelectItem></SelectGroup></SelectContent></Select>
      </div>
    </template>
    <p v-if="!rows.length" class="panel text-muted-foreground px-4 py-5">{{ loading ? '正在读取' : '没有公告。' }}</p>
    <template v-else>
      <div class="grid gap-3 sm:grid-cols-3 md:gap-4 lg:grid-cols-[1.35fr_1fr_1fr]">
        <button v-for="row in rows.slice(0, 3)" :key="`${row.gameId}:${row.url || row.title}`" type="button" class="panel group/news focus-visible:ring-ring/50 flex overflow-hidden text-left outline-none focus-visible:ring-3 sm:flex-col" @click="article = articleOf(row)">
          <span class="bg-muted relative block w-[38%] shrink-0 overflow-hidden sm:h-40 sm:w-full"><Picture :candidates="[...(articleOf(row) ? articleArtwork(articleOf(row)) : []), heroArt(row.gameId)]" class="absolute inset-0 size-full object-cover object-[50%_25%] transition-transform duration-500 group-hover/news:scale-[1.04]" /></span>
          <span class="block min-w-0 px-4 py-3"><span class="text-muted-foreground flex items-center gap-2 text-[13px]"><LineBadge :game="row.gameId" size="sm" />{{ note(row) }}</span><span class="mt-1 line-clamp-3 text-[15px] leading-snug font-semibold [overflow-wrap:anywhere]">{{ row.title }}</span></span>
        </button>
      </div>
      <ul v-if="rows.length > 3" class="panel mt-3 px-4 md:mt-4 md:columns-2 md:gap-10"><li v-for="row in rows.slice(3)" :key="`${row.gameId}:${row.url || row.title}`" class="flex break-inside-avoid gap-3 border-b py-3 last:border-b-0"><LineBadge :game="row.gameId" /><div class="min-w-0"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" @click="article = articleOf(row)">{{ row.title }}</button><p class="text-muted-foreground text-[13px]">{{ note(row) }}</p></div></li></ul>
    </template>
    <ArticleSheet :article="article" @close="article = null" />
  </Block>
</template>
