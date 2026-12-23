<script setup>
import { computed, ref, watch } from 'vue'
import { ARTICLE_CATEGORIES, contentNote, prepareArticles } from '../../articles.js'
import { friendlyDataError } from '../../cloud-display.js'
import { articleArtwork } from '../../game-visuals.js'
import { collectionState, hasFreshPublicFallback } from '../../snapshot-state.js'
import { Button } from '@/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { eventStandIn, heroArt } from '@/app/art.js'
import { readAt } from '@/app/format.js'
import ArticleSheet from './ArticleSheet.vue'
import Block from './Block.vue'
import Notice from './Notice.vue'
import Picture from './Picture.vue'

/** Notices of one game, by subject, with the text on demand: the newest three as pictures, the others as a short list. */
const props = defineProps({ game: { type: String, required: true }, snapshots: { type: Array, required: true }, title: { type: String, default: '公告与资讯' }, now: { type: Number, default: () => Date.now() } })
const STEP = 20, LEAD = 3
const category = ref('all'), article = ref(null), limit = ref(STEP)
const known = computed(() => props.snapshots.filter(Boolean)), rows = computed(() => prepareArticles(known.value))
const categories = computed(() => ARTICLE_CATEGORIES.map(rule => ({ ...rule, count: rows.value.filter(row => row.categoryId === rule.id).length })).filter(rule => rule.count))
const shown = computed(() => category.value === 'all' ? rows.value : rows.value.filter(row => row.categoryId === category.value))
watch(categories, list => { if (category.value !== 'all' && !list.some(rule => rule.id === category.value)) category.value = 'all' })
watch(category, () => { limit.value = STEP })
const failed = computed(() => known.value.filter(snapshot => collectionState(snapshot) === 'failed'))
const partial = computed(() => failed.value.length > 0 && failed.value.every(hasFreshPublicFallback))
const reason = computed(() => friendlyDataError(failed.value[0]?.error || failed.value[0]?.poll_status?.error))
const fetchedAt = computed(() => known.value.map(snapshot => snapshot.fetched_at).filter(Boolean).sort().at(-1))
const emptyText = computed(() => !known.value.length ? '正在读取' : known.value.some(snapshot => collectionState(snapshot) === 'never') ? '还没有采集过公告，首次采集完成后显示。' : '来源读取成功，目前没有公告。')
// A notice without a picture gets one of the same game, so that the cards stay cards.
// The same one does not stand twice within three.
const pictures = computed(() => {
  const near = [], found = {}
  for (const row of shown.value.slice(0, limit.value)) {
    const own = articleArtwork(row), pick = name => eventStandIn({ name, category: row.categoryLabel, gameId: props.game })
    let name = row.title, art = pick(name)
    for (let turn = 0; turn < 4 && near.includes(art); turn++) art = pick(name += ' ')
    near.push(own.length ? '' : art); if (near.length > LEAD - 1) near.shift()
    found[row.key] = { own, art: [art, heroArt(props.game)] }
  }
  return found
})
const candidates = row => [...pictures.value[row.key].own, ...pictures.value[row.key].art]
const note = row => [row.categoryLabel, row.source_name, row.published_at ? readAt(row.published_at, props.now) : '时间未提供', row.source_stale && '来源异常，保留旧记录'].filter(Boolean).join('，')
</script>
<template>
  <Block plain :title="title" :note="fetchedAt ? `读取于 ${readAt(fetchedAt, now)}` : ''">
    <template #actions><slot name="actions" /></template>
    <Notice v-if="failed.length" class="mb-3" :title="partial ? '部分来源不可用，显示其他来源的内容' : `采集失败，${rows.length ? '显示上次的内容' : '还没有可以显示的内容'}`">{{ partial ? '' : reason }}</Notice>
    <Notice v-else-if="known.some(snapshot => snapshot.stale)" class="mb-3">内容可能过期，以原文为准。</Notice>
    <ToggleGroup v-if="categories.length > 1" :model-value="category" type="single" class="mb-4 md:flex-wrap" aria-label="按主题筛选" @update:model-value="value => { if (value) category = value }"><ToggleGroupItem value="all">全部 {{ rows.length }}</ToggleGroupItem><ToggleGroupItem v-for="rule in categories" :key="rule.id" :value="rule.id">{{ rule.label }} {{ rule.count }}</ToggleGroupItem></ToggleGroup>
    <p v-if="!rows.length && !failed.length" role="status" class="panel text-muted-foreground px-4 py-6">{{ emptyText }}</p>
    <div v-if="shown.length" class="grid gap-3 sm:grid-cols-2 md:gap-4 lg:grid-cols-[1.35fr_1fr_1fr]">
      <button v-for="(row, index) in shown.slice(0, LEAD)" :key="row.key" type="button" class="panel group/news hover:border-(--line)/45 focus-visible:ring-ring/50 flex flex-col overflow-hidden text-left outline-none focus-visible:ring-3" :class="!index && 'sm:col-span-full lg:col-span-1'" @click="article = row">
        <span class="bg-muted relative block w-full shrink-0 overflow-hidden" :class="index ? 'h-40 lg:h-52' : 'h-44 md:h-60 lg:h-52'"><Picture :candidates="candidates(row)" class="absolute inset-0 size-full object-cover object-[50%_22%] transition-transform duration-500 group-hover/news:scale-[1.04]" :eager="!index" /></span>
        <span class="flex w-full flex-1 flex-col gap-1.5 px-4 pt-3.5 pb-4 md:px-[1.125rem]">
          <span class="text-muted-foreground text-[13px]">{{ note(row) }}</span>
          <span class="line-clamp-3 [overflow-wrap:anywhere]" :class="index ? 'text-[17px] leading-snug font-semibold' : 'title text-xl leading-snug md:text-[1.375rem]'">{{ row.title }}</span>
          <span class="text-muted-foreground line-clamp-2 text-[13.5px] leading-relaxed [overflow-wrap:anywhere]">{{ row.excerpt || contentNote(row) || '正文只有图片，点开查看。' }}</span>
        </span>
      </button>
    </div>
    <ul v-if="shown.length > LEAD" class="panel mt-3 grid gap-x-10 px-4 py-1 md:mt-4 md:px-5 lg:grid-cols-2">
      <li v-for="row in shown.slice(LEAD, limit)" :key="row.key" class="flex min-w-0 border-b last:border-b-0 lg:nth-last-2:odd:border-b-0">
        <button type="button" class="group/news focus-visible:ring-ring/50 flex w-full items-center gap-3.5 rounded-sm py-3 text-left outline-none focus-visible:ring-3" @click="article = row">
          <span class="bg-muted relative block h-[3.75rem] w-24 shrink-0 overflow-hidden rounded-md sm:w-28"><Picture :candidates="candidates(row)" class="absolute inset-0 size-full object-cover object-[50%_22%]" /></span>
          <span class="min-w-0"><span class="line-clamp-2 leading-snug font-semibold underline-offset-4 [overflow-wrap:anywhere] group-hover/news:underline">{{ row.title }}</span><span class="text-muted-foreground mt-0.5 block text-[13px]">{{ note(row) }}</span></span>
        </button>
      </li>
    </ul>
    <Button v-if="shown.length > limit" variant="outline" class="mt-4 w-full" @click="limit += STEP">再显示 {{ Math.min(STEP, shown.length - limit) }} 篇</Button>
    <ArticleSheet :article="article" :art="pictures[article?.key]?.art" @close="article = null" />
  </Block>
</template>
