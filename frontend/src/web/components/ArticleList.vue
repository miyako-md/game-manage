<script setup>
import { computed, ref, watch } from 'vue'
import { ARTICLE_CATEGORIES, contentNote, prepareArticles } from '../../articles.js'
import { friendlyDataError } from '../../cloud-display.js'
import { articleArtwork } from '../../game-visuals.js'
import { collectionState, hasFreshPublicFallback } from '../../snapshot-state.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { readAt } from '@/app/format.js'
import ArticleSheet from './ArticleSheet.vue'
import Block from './Block.vue'
import Notice from './Notice.vue'
import OutLink from './OutLink.vue'
import Picture from './Picture.vue'

/** Notices of one game, by subject, with the text on demand. */
const props = defineProps({ snapshots: { type: Array, required: true }, title: { type: String, default: '公告与资讯' }, now: { type: Number, default: () => Date.now() } })
const STEP = 20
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
</script>
<template>
  <Block :title="title" :note="fetchedAt ? `读取于 ${readAt(fetchedAt, now)}` : ''">
    <template #actions><slot name="actions" /></template>
    <Notice v-if="failed.length" class="mb-3" :title="partial ? '部分来源不可用，显示其他来源的内容' : `采集失败，${rows.length ? '显示上次的内容' : '还没有可以显示的内容'}`">{{ partial ? '' : reason }}</Notice>
    <Notice v-else-if="known.some(snapshot => snapshot.stale)" class="mb-3">内容可能过期，以原文为准。</Notice>
    <ToggleGroup v-if="rows.length" :model-value="category" type="single" variant="outline" size="sm" class="mb-2 flex-wrap" aria-label="按主题筛选" @update:model-value="value => { if (value) category = value }"><ToggleGroupItem value="all" class="px-2.5">全部 {{ rows.length }}</ToggleGroupItem><ToggleGroupItem v-for="rule in categories" :key="rule.id" :value="rule.id" class="px-2.5">{{ rule.label }} {{ rule.count }}</ToggleGroupItem></ToggleGroup>
    <p v-if="!rows.length && !failed.length" role="status" class="text-muted-foreground border-b py-6">{{ emptyText }}</p>
    <ul>
      <li v-for="row in shown.slice(0, limit)" :key="row.key" class="flex gap-4 border-b py-3">
        <Picture :candidates="articleArtwork(row)" class="hidden h-20 w-36 shrink-0 rounded-md object-cover sm:block" />
        <div class="min-w-0 flex-1">
          <button type="button" class="focus-visible:ring-ring/50 rounded-sm text-left text-base font-medium underline-offset-4 outline-none [overflow-wrap:anywhere] hover:underline focus-visible:ring-3" @click="article = row">{{ row.title }}</button>
          <p class="text-muted-foreground text-[13px]">{{ [row.categoryLabel, row.source_name, row.published_at && readAt(row.published_at, now), row.source_stale && '来源异常，保留旧记录'].filter(Boolean).join(' · ') }}<OutLink v-if="row.url" :href="row.url" class="ml-2">原文</OutLink></p>
          <p class="mt-1 line-clamp-2 max-w-prose [overflow-wrap:anywhere]">{{ row.excerpt || contentNote(row) || '正文只有图片，点标题查看。' }}</p>
          <div v-if="row.tags.length" class="mt-1.5 flex flex-wrap gap-1.5"><Badge v-for="tag in row.tags" :key="tag" variant="secondary">{{ tag }}</Badge></div>
        </div>
      </li>
    </ul>
    <Button v-if="shown.length > limit" variant="outline" size="sm" class="mt-3" @click="limit += STEP">再显示 {{ Math.min(STEP, shown.length - limit) }} 篇</Button>
    <ArticleSheet :article="article" @close="article = null" />
  </Block>
</template>
