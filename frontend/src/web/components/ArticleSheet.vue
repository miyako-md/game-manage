<script setup>
import { ref, watch } from 'vue'
import { contentNote } from '../../articles.js'
import { Badge } from '@/components/ui/badge'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Notice from './Notice.vue'
import OutLink from './OutLink.vue'
import { readAt } from '@/app/format.js'

/** One prepared article (articles.js) as a reading sheet; null closes it. */
const props = defineProps({ article: { type: Object, default: null } })
const emit = defineEmits(['close'])
const shown = ref(null)
watch(() => props.article, article => { if (article) shown.value = article }, { immediate: true })
const external = article => ['video', 'external'].includes(article.content_status)
</script>
<template>
  <Sheet :open="!!article" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <template v-if="shown">
        <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl leading-snug [overflow-wrap:anywhere]">{{ shown.title }}</SheetTitle><SheetDescription>{{ [shown.categoryLabel, shown.source_name, shown.published_at && readAt(shown.published_at, Date.now())].filter(Boolean).join(' · ') }}</SheetDescription></SheetHeader>
        <div class="flex flex-1 flex-col gap-4 overflow-y-auto overscroll-contain px-5 py-5" tabindex="0" role="region" aria-label="正文">
          <div v-if="shown.tags.length" class="flex flex-wrap gap-1.5"><Badge v-for="tag in shown.tags" :key="tag" variant="secondary">{{ tag }}</Badge></div>
          <Notice v-if="shown.source_stale">内容待更新，当前显示已保存的记录。</Notice>
          <Notice v-if="contentNote(shown)">{{ contentNote(shown) }}</Notice>
          <p v-if="shown.body && !external(shown)" class="max-w-prose text-base leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]">{{ shown.body }}</p>
          <p v-else-if="shown.excerpt" class="max-w-prose text-base leading-relaxed [overflow-wrap:anywhere]">{{ shown.excerpt }}</p>
          <template v-if="!external(shown)"><img v-for="(url, index) in shown.images" :key="url" :src="url" :alt="`${shown.title}，原文图片 ${index + 1}`" loading="lazy" referrerpolicy="no-referrer" class="h-auto max-w-full rounded-md" /></template>
          <p class="flex flex-wrap gap-x-4 gap-y-2 border-t pt-4"><OutLink v-for="(link, index) in shown.links" :key="link.url" :href="link.url">{{ index === 0 ? '查看原文' : link.name }}</OutLink><span v-if="!shown.links.length" class="text-muted-foreground">没有原文链接</span></p>
        </div>
      </template>
    </SheetContent>
  </Sheet>
</template>
