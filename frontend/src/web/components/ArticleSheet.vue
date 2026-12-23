<script setup>
import { computed, ref, watch } from 'vue'
import { contentNote } from '../../articles.js'
import { articleArtwork } from '../../game-visuals.js'
import { Badge } from '@/components/ui/badge'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Notice from './Notice.vue'
import OutLink from './OutLink.vue'
import Picture from './Picture.vue'
import { readAt } from '@/app/format.js'

/** One prepared article (articles.js) as a reading sheet; null closes it. `art` are pictures of the game for an article that has none of its own. */
const props = defineProps({ article: { type: Object, default: null }, art: { type: Array, default: () => [] } })
const emit = defineEmits(['close'])
const shown = ref(null), standIns = ref([]), upright = ref(false)
watch(() => props.article, article => { if (article) { shown.value = article; standIns.value = props.art; upright.value = false } }, { immediate: true })
const external = article => ['video', 'external'].includes(article.content_status)
// The first picture opens the sheet uncut. A long one, such as a chart to scroll through, stays in the text instead.
const first = computed(() => articleArtwork(shown.value)[0]), lead = computed(() => [upright.value ? '' : first.value, ...standIns.value].filter(Boolean))
const images = computed(() => external(shown.value) ? [] : shown.value.images.filter(url => upright.value || url !== first.value))
function measure({ target }) { if (target.naturalHeight > target.naturalWidth * 0.8) upright.value = true }
</script>
<template>
  <Sheet :open="!!article" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl" :class="lead.length && '[&>[data-slot=sheet-close]]:bg-black/60 [&>[data-slot=sheet-close]]:text-white'">
      <div v-if="shown" class="focus-visible:ring-ring/50 flex-1 overflow-y-auto overscroll-contain outline-none focus-visible:ring-3 focus-visible:ring-inset" tabindex="0" role="region" aria-label="正文">
        <Picture :key="shown.key" :candidates="lead" :alt="first && !upright ? `${shown.title}，原文图片 1` : ''" class="bg-muted h-auto min-h-40 w-full object-cover" eager @load="measure" />
        <SheetHeader class="gap-1.5 px-5 pt-5 pb-0 md:px-7" :class="!lead.length && 'pr-14 md:pr-14'"><SheetDescription>{{ [shown.categoryLabel, shown.source_name, shown.published_at && readAt(shown.published_at, Date.now())].filter(Boolean).join('，') }}</SheetDescription><SheetTitle class="title text-2xl leading-snug [overflow-wrap:anywhere] md:text-[1.75rem]">{{ shown.title }}</SheetTitle></SheetHeader>
        <div class="flex flex-col gap-4 px-5 pt-4 pb-8 md:px-7">
          <div v-if="shown.tags.length" class="flex flex-wrap gap-1.5"><Badge v-for="tag in shown.tags" :key="tag" variant="secondary">{{ tag }}</Badge></div>
          <Notice v-if="shown.source_stale">内容待更新，当前显示已保存的记录。</Notice>
          <Notice v-if="contentNote(shown)">{{ contentNote(shown) }}</Notice>
          <p v-if="shown.body && !external(shown)" class="max-w-prose text-base leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]">{{ shown.body }}</p>
          <p v-else-if="shown.excerpt" class="max-w-prose text-base leading-relaxed [overflow-wrap:anywhere]">{{ shown.excerpt }}</p>
          <img v-for="url in images" :key="url" :src="url" :alt="`${shown.title}，原文图片 ${shown.images.indexOf(url) + 1}`" loading="lazy" referrerpolicy="no-referrer" class="h-auto max-w-full rounded-md" />
          <p class="flex flex-wrap gap-x-4 gap-y-2 border-t pt-4"><OutLink v-for="(link, index) in shown.links" :key="link.url" :href="link.url">{{ index === 0 ? '查看原文' : link.name }}</OutLink><span v-if="!shown.links.length" class="text-muted-foreground">没有原文链接</span></p>
        </div>
      </div>
    </SheetContent>
  </Sheet>
</template>
