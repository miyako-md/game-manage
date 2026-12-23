<script setup>
import { computed, ref } from 'vue'
import { prepareArticles } from '../../../articles.js'
import { collectionState, hasFreshPublicFallback } from '../../../snapshot-state.js'
import { displayBeijing } from '../../../time.js'
import { readAt } from '@/app/format.js'
import { gameAddress } from '@/app/router.js'
import { Button } from '@/components/ui/button'
import ArticleSheet from '@/components/ArticleSheet.vue'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import { useGame } from '../use-game.js'
/** The five newest notices; a click opens the text. */
const { snapshots, now } = useGame(), article = ref(null)
const known = computed(() => [snapshots.value.news, snapshots.value.announcement].filter(Boolean)), rows = computed(() => prepareArticles(known.value).slice(0, 5))
const failed = computed(() => known.value.filter(snapshot => collectionState(snapshot) === 'failed')), partial = computed(() => failed.value.length > 0 && failed.value.every(hasFreshPublicFallback))
const fetchedAt = computed(() => known.value.map(snapshot => snapshot.fetched_at).filter(Boolean).sort().at(-1))
// A notice dated by day has no time of day to show.
const published = value => !value ? '发布时间未提供' : /^\d{4}-\d{2}-\d{2}$/.test(value) ? displayBeijing(value).slice(0, 10) : readAt(value, now.value)
const empty = computed(() => !known.value.length ? '正在读取' : known.value.some(snapshot => collectionState(snapshot) === 'never') ? '还没有采集过公告。' : '目前没有公告。')
</script>
<template>
  <Block title="最新公告" :note="fetchedAt ? `读取于 ${readAt(fetchedAt, now)}` : ''">
    <template #actions><Button as="a" size="sm" variant="ghost" class="-my-1.5" :href="gameAddress('endfield', 'news')">全部公告</Button></template>
    <Notice v-if="failed.length" class="mb-2">{{ partial ? '部分公告没有更新，先显示已有内容。' : rows.length ? '公告没有更新，显示上次的内容。' : '公告读取失败，请稍后再试。' }}</Notice>
    <ol v-if="rows.length"><li v-for="row in rows" :key="row.key" class="border-t py-2.5 first:border-t-0 first:pt-0 last:pb-0"><button type="button" class="focus-visible:ring-ring/50 group block min-h-11 w-full rounded-sm text-left outline-none focus-visible:ring-3" @click="article = row"><span class="block font-medium underline-offset-4 [overflow-wrap:anywhere] group-hover:underline">{{ row.title }}</span><span class="text-muted-foreground block text-[13px]">{{ [row.categoryLabel, row.source_name, published(row.published_at), row.source_stale && '来源待更新'].filter(Boolean).join('，') }}</span></button></li></ol>
    <p v-else-if="!failed.length" class="text-muted-foreground">{{ empty }}</p>
    <ArticleSheet :article="article" @close="article = null" />
  </Block>
</template>
