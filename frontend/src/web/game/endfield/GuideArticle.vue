<script setup>
import { computed } from 'vue'
import { safeExternalUrl } from '../../../endfield-tools-api.js'
import OutLink from '@/components/OutLink.vue'
import Picture from '@/components/Picture.vue'
import GuideFit from '@/tools/GuideFit.vue'
import { checkedPoints, guideCover, reviewedOn, separateReview } from './guides.js'
/** One guide: the advice, how it fits the reader's own operators, and each source on its own. In an operator's panel (`inSheet`) the name already stands above it. */
const props = defineProps({ guide: { type: Object, required: true }, operators: { type: Array, default: () => [] }, inSheet: Boolean })
const points = computed(() => checkedPoints(props.guide)), review = computed(() => separateReview(props.guide))
const version = value => value ? `V${value}` : '版本未确认'
</script>
<template>
  <article class="flex flex-col gap-4">
    <p v-if="inSheet" class="max-w-prose">{{ guide.advice }}</p>
    <header v-else class="flex items-start gap-3"><Picture :key="guide.id" :candidates="guideCover(guide)" class="size-12 shrink-0 rounded-md object-contain" /><div class="min-w-0"><h3 class="title text-xl leading-tight">{{ guide.name }}培养攻略</h3><p class="mt-1 max-w-prose">{{ guide.advice }}</p></div></header>
    <GuideFit game="endfield" reviewed :guide="guide" :roles="operators" :checked="guide.checkedAt" :published="guide.updatedAt ? `资料更新于 ${guide.updatedAt}` : ''" :version="`适用版本${guide.version}`" :source="guide.source" coverage="社区攻略摘要" />
    <p class="flex flex-wrap gap-x-4 gap-y-1"><OutLink v-if="safeExternalUrl(guide.url)" :href="guide.url" referrerpolicy="no-referrer">查看原帖</OutLink><OutLink v-if="guide.teamUrl && guide.teamUrl !== guide.url && safeExternalUrl(guide.teamUrl)" :href="guide.teamUrl" referrerpolicy="no-referrer">配队出处</OutLink></p>
    <section v-if="points.length"><h4 class="font-medium">一图流核对结果，{{ points.length }} 项</h4><p class="text-muted-foreground text-[13px]">核对于 {{ reviewedOn }}，各项以所列版本为准。</p>
      <dl class="mt-1"><div v-for="point in points" :key="point.key" class="grid gap-x-4 border-b py-2 sm:grid-cols-[6rem_minmax(0,1fr)]"><dt class="text-muted-foreground">{{ point.title }}</dt><dd>{{ point.summary }}<span v-if="point.source" class="text-muted-foreground block text-[13px]"><OutLink v-if="safeExternalUrl(point.source.url)" :href="point.source.url">{{ point.source.author }}</OutLink><template v-else>{{ point.source.author }}</template>，{{ version(point.source.version) }}，第 {{ point.page }} 页</span></dd></div></dl>
    </section>
    <section v-if="review"><h4 class="font-medium">一图流，{{ review.author }}，{{ version(review.version) }}</h4><p class="text-muted-foreground text-[13px]">独立的原帖，核对于 {{ review.checked }}，和上面的资料分开参考。</p>
      <dl class="mt-1"><div v-for="point in review.points" :key="point.key" class="grid gap-x-4 border-b py-2 sm:grid-cols-[6rem_minmax(0,1fr)]"><dt class="text-muted-foreground">{{ point.title }}</dt><dd>{{ point.summary }}<span class="text-muted-foreground block text-[13px]">第 {{ point.page }} 页</span></dd></div></dl>
      <OutLink v-if="safeExternalUrl(review.url)" :href="review.url" class="mt-2 pointer-coarse:min-h-11 pointer-coarse:items-center">查看{{ review.title }}</OutLink>
    </section>
  </article>
</template>
