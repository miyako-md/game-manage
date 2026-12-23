<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { requestJson } from '../../../http-client.js'
import { safeExternalUrl } from '../../../endfield-tools-api.js'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import OutLink from '@/components/OutLink.vue'
import GuideArticle from './GuideArticle.vue'
import { findGuides, isOwned } from './guides.js'
import { rows, timeOf } from './profile.js'
import { useRequest } from './requests.js'

/** The guide collection. Everyone may read it; with a roster it can be narrowed to the reader's own operators. */
const props = defineProps({ operators: { type: Array, default: () => [] } })
const search = ref(''), onlyOwned = ref(false), chosen = ref('')
watch([search, onlyOwned], () => { chosen.value = '' })
const available = computed(() => findGuides(search.value, onlyOwned.value, props.operators))
const guide = computed(() => chosen.value ? available.value.find(item => item.id === chosen.value) : search.value ? available.value.length === 1 ? available.value[0] : null : available.value.find(item => isOwned(item, props.operators)) || available.value[0])
// New posts are only listed. They never replace a summary that was checked.
const { data, error, load } = useRequest(signal => requestJson('/api/public/endfield/guides', { signal }))
onMounted(() => load())
const posts = computed(() => rows(data.value?.new_posts).filter(post => post?.title && safeExternalUrl(post.url)))
</script>
<template>
  <div class="flex flex-col gap-4">
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2"><Input v-model="search" type="search" class="w-full sm:w-64" aria-label="搜索干员攻略" placeholder="输入干员名称或别名" /><label class="flex items-center gap-2 pointer-coarse:min-h-11"><Checkbox v-model="onlyOwned" />只看已拥有</label><span class="text-muted-foreground" role="status">{{ available.length }} 篇攻略</span></div>
    <ToggleGroup v-if="available.length" type="single" variant="outline" size="sm" :spacing="1" :model-value="guide?.id" class="max-h-40 flex-wrap overflow-y-auto" aria-label="选择干员攻略" @update:model-value="value => { if (value) chosen = value }"><ToggleGroupItem v-for="item in available" :key="item.id" :value="item.id" class="px-2.5">{{ item.name }}</ToggleGroupItem></ToggleGroup>
    <GuideArticle v-if="guide" :guide="guide" :operators="operators" />
    <p v-else class="text-muted-foreground">{{ onlyOwned && !operators.length ? '还没有你的干员数据，关闭“只看已拥有”可以浏览全部攻略。' : available.length ? '请选择要查看的干员。' : '没有匹配的攻略，可以调整条件，或查看下面的外部攻略。' }}</p>
    <details class="border-t pt-3"><summary class="cursor-pointer font-medium">社区新帖，{{ posts.length }} 篇待核对</summary>
      <p class="text-muted-foreground mt-1 text-[13px]">{{ error ? '暂时无法读取新帖，已收录的攻略仍可查看。' : `${data?.checked_at ? `上次检查于 ${timeOf(data.checked_at)}。` : '还没有检查记录。'}新帖不会自动替换已核对的摘要。` }}</p>
      <ul><li v-for="post in posts" :key="post.url" class="border-b py-2"><OutLink :href="post.url" class="pointer-coarse:min-h-11 pointer-coarse:items-center" referrerpolicy="no-referrer">{{ post.title }}</OutLink><span v-if="post.published_at" class="text-muted-foreground ml-2 text-[13px]">{{ timeOf(post.published_at) }}</span></li></ul>
    </details>
  </div>
</template>
