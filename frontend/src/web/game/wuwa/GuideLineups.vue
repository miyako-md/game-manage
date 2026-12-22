<script setup>
import { computed, ref } from 'vue'
import { safeWuwaIcon } from '../../../wuwa-icons.js'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Picture from '@/components/Picture.vue'
/** The line-up pictures of one post, one at a time; a click opens the original size. */
const props = defineProps({ guide: { type: Object, required: true } })
const index = ref('0'), images = computed(() => (props.guide.lineupImages || []).map(safeWuwaIcon).filter(Boolean)), current = computed(() => images.value[Number(index.value)])
</script>
<template>
  <figure>
    <ToggleGroup v-if="images.length > 1" :model-value="index" type="single" variant="outline" size="sm" class="mb-2 flex-wrap" aria-label="选择阵容图" @update:model-value="next => { if (next) index = next }"><ToggleGroupItem v-for="(url, number) in images" :key="url" :value="String(number)" class="px-2.5">图 {{ number + 1 }}</ToggleGroupItem></ToggleGroup>
    <a :href="current" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer" class="focus-visible:ring-ring/50 block rounded-md outline-none focus-visible:ring-3" :aria-label="`在新标签页打开${guide.scope}的阵容图 ${Number(index) + 1}`"><Picture :candidates="[current]" :alt="`${guide.author}的${guide.scope}阵容图 ${Number(index) + 1}`" class="w-full rounded-md"><span class="bg-muted text-muted-foreground block rounded-md px-3.5 py-6 text-center">图片没有加载，点击在新标签页打开，或查看原帖。</span></Picture></a>
    <figcaption class="text-muted-foreground mt-1 text-[13px]">{{ guide.author }}原帖的配图，第 {{ Number(index) + 1 }} 张，共 {{ images.length }} 张</figcaption>
  </figure>
</template>
