<script setup>
import { computed, ref } from 'vue'
import { ChevronDownIcon } from '@lucide/vue'
import { recentNews } from '../../dashboard.js'
import { prepareArticles } from '../../articles.js'
import { articleArtwork } from '../../game-visuals.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import ArticleSheet from '@/components/ArticleSheet.vue'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { clock, dayName } from '@/app/format.js'
import { gameOf } from '@/app/games.js'
import { summaryOf } from './model.js'

/** The three newest notices as cards; five more and the filters on demand. */
const props = defineProps({ cards: { type: Array, required: true }, snapshots: { type: Object, required: true }, now: { type: Number, required: true }, loading: Boolean })
const game = ref('all'), source = ref('all'), article = ref(null), more = ref(false)
const all = computed(() => recentNews(props.cards, props.snapshots)), articles = computed(() => Object.fromEntries(props.cards.map(card => [card.game_id, prepareArticles([props.snapshots[card.game_id]?.news, props.snapshots[card.game_id]?.announcement])])))
const articleOf = row => (articles.value[row.gameId] || []).find(item => row.url ? item.links.some(link => link.url === row.url) : item.title === row.title) || null
const rows = computed(() => all.value.filter(row => (game.value === 'all' || row.gameId === game.value) && (source.value === 'all' || row.source === source.value)).slice(0, 8)
  .map(row => { const found = articleOf(row); return { ...row, key: `${row.gameId}:${row.url || row.title}`, article: found, pictures: [...(found ? articleArtwork(found) : []), heroArt(row.gameId)], summary: summaryOf(found) } }))
const note = row => [gameOf(row.gameId).display_name, row.source_name || '来源未提供', row.publishedTime ? `${dayName(row.publishedTime, props.now)} ${clock(row.publishedTime)}` : '时间未提供', row.stale && '来源待更新'].filter(Boolean).join('，')
// A filter that is out of sight must not go on hiding notices.
function toggle() { more.value = !more.value; if (!more.value) game.value = source.value = 'all' }
</script>
<template>
  <Block title="新公告" plain>
    <template v-if="all.length" #actions>
      <div class="flex flex-wrap items-center gap-2 pointer-coarse:-my-1.5">
        <template v-if="more">
          <Select v-model="game"><SelectTrigger size="sm" aria-label="公告的游戏"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部游戏</SelectItem><SelectItem v-for="card in cards" :key="card.game_id" :value="card.game_id">{{ card.display_name }}</SelectItem></SelectGroup></SelectContent></Select>
          <Select v-model="source"><SelectTrigger size="sm" aria-label="公告的来源"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem value="all">全部来源</SelectItem><SelectItem value="bilibili">B 站官号</SelectItem></SelectGroup></SelectContent></Select>
        </template>
        <Button variant="ghost" size="sm" class="text-muted-foreground hover:text-foreground" :aria-expanded="more" @click="toggle">{{ more ? '收起' : '更多公告' }}<ChevronDownIcon data-icon="inline-end" class="transition-transform" :class="more && 'rotate-180'" /></Button>
      </div>
    </template>
    <p v-if="!rows.length" class="panel text-muted-foreground px-4 py-5">{{ loading ? '正在读取' : '没有公告。' }}</p>
    <template v-else>
      <div class="grid gap-3.5 sm:grid-cols-2 md:gap-[18px] lg:grid-cols-[1.35fr_1fr_1fr]" :class="rows.length > 3 && '3xl:grid-cols-[1.35fr_1fr_1fr_1fr]'">
        <button v-for="(row, index) in rows.slice(0, 4)" :key="row.key" type="button" class="panel group/news focus-visible:ring-ring/50 flex flex-col overflow-hidden text-left transition-[border-color,transform] outline-none hover:-translate-y-0.5 hover:border-[color-mix(in_oklab,var(--line)_45%,var(--border))] focus-visible:ring-3" :class="['line-' + row.gameId, !index && 'sm:max-lg:col-span-2', index === 3 && 'max-3xl:hidden']" @click="article = row.article">
          <span class="bg-muted relative block h-36 w-full shrink-0 overflow-hidden md:h-[158px]"><Picture :candidates="row.pictures" class="absolute inset-0 size-full object-cover object-[50%_22%] transition-transform duration-500 group-hover/news:scale-[1.04]" /></span>
          <span class="flex min-w-0 flex-col gap-1.5 px-[18px] pt-3.5 pb-[18px]"><span class="text-muted-foreground flex items-center gap-[7px] text-[13px]"><LineBadge :game="row.gameId" size="sm" class="size-5" />{{ note(row) }}</span><span class="line-clamp-2 text-[17px] leading-[1.4] font-semibold [overflow-wrap:anywhere]">{{ row.title }}</span><span v-if="row.summary" class="text-muted-foreground line-clamp-2 text-[13.5px] leading-[1.55] [overflow-wrap:anywhere]">{{ row.summary }}</span></span>
        </button>
      </div>
      <ul v-if="more && rows.length > 3" class="panel mt-3.5 px-[18px] md:mt-[18px] md:columns-2 md:gap-10"><li v-for="(row, index) in rows.slice(3)" :key="row.key" :class="!index && '3xl:hidden'" class="flex break-inside-avoid items-center gap-3 border-b py-3 last:border-b-0"><LineBadge :game="row.gameId" /><div class="min-w-0"><button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" @click="article = row.article">{{ row.title }}</button><p class="text-muted-foreground text-[13px]">{{ note(row) }}</p></div></li></ul>
    </template>
    <ArticleSheet :article="article" @close="article = null" />
  </Block>
</template>
