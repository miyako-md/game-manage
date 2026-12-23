<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { RefreshCwIcon } from '@lucide/vue'
import { friendlyDataError } from '../../../cloud-display.js'
import { characterId } from '../../../character-search.js'
import { ownedGuideRoles } from '../../../guide-search.js'
import { nteGuideIcon, tokenizeNteGuide } from '../../../nte-icons.js'
import { safeGuideUrl } from '../../../nte-guides-api.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import Picture from '@/components/Picture.vue'
import { readAt } from '@/app/format.js'
import GuideFit from '@/tools/GuideFit.vue'
import { useGame } from '../use-game.js'
import Thumb from './Thumb.vue'
import { useGuideSource } from './guides.js'
import { guideMeta, roleName, supplementLinks } from './model.js'

/** One guide: whose it is, how it fits the reader's characters, the advice by subject and the original pictures. */
const props = defineProps({ guide: { type: Object, required: true }, catalog: { type: Object, required: true }, roles: { type: Array, required: true }, inSheet: Boolean })
const emit = defineEmits(['role'])
const { isAdmin, now } = useGame()
const meta = computed(() => props.catalog.sources?.find(row => row.id === props.guide.source_id)), previous = computed(() => props.catalog.sources?.find(row => row.id === props.guide.previous_source))
const original = computed(() => safeGuideUrl(meta.value?.url)), earlier = computed(() => safeGuideUrl(previous.value?.url)), newer = computed(() => safeGuideUrl(props.guide.newer_source?.url))
const owned = computed(() => props.inSheet ? [] : ownedGuideRoles('nte', props.guide, props.roles))
const { data: source, loading, error, read } = useGuideSource(() => props.guide.source_id)

const page = ref(props.guide.pages?.[0] || 1), pictures = ref(null)
const images = computed(() => source.value?.images || []), picture = computed(() => safeGuideUrl(images.value[page.value - 1], true))
watch(() => props.guide.id, () => { page.value = props.guide.pages?.[0] || 1 })
watch(images, list => { if (list.length && page.value > list.length) page.value = list.length })
const hasPage = section => section.pages.some(number => number <= images.value.length)
async function showPage(section) {
  page.value = section.pages.find(number => number <= images.value.length)
  await nextTick()
  pictures.value?.scrollIntoView?.({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}
const summarised = computed(() => props.guide.status === 'reviewed' || props.guide.sections?.some(section => section.items.length))
const partial = computed(() => props.guide.partial_reviewed_at)
const sourceNote = computed(() => error.value || source.value?.error ? friendlyDataError(error.value || source.value.error) : source.value?.refresh_deferred ? '刚刚已经读取过原帖，请稍后再试。' : source.value?.stale ? '当前是较早保存的原帖。' : '')
</script>
<template>
  <article class="flex min-w-0 flex-col gap-5">
    <header class="flex flex-wrap items-center gap-x-4 gap-y-2">
      <Thumb v-if="!inSheet" :candidates="[nteGuideIcon(guide.name)]" :name="guide.name" class="size-14 text-xl" />
      <div class="min-w-0 flex-1"><h3 v-if="!inSheet" class="title text-2xl">{{ guide.name }}的培养攻略</h3><p class="text-muted-foreground text-[13px]">{{ [guideMeta(guide), meta?.version ? `依据 ${meta.version} 版本的资料` : '资料的版本没有确认'].filter(Boolean).join('，') }}</p></div>
      <Button v-for="role in owned" :key="characterId(role)" size="sm" variant="outline" @click="emit('role', characterId(role))">查看我的{{ roleName(role) }}</Button>
    </header>
    <GuideFit game="nte" :guide="guide" :roles="roles" :source="meta?.author" :version="meta?.version ? `${meta.version} 版本` : ''" :published="meta?.published_at ? `原帖发布于 ${readAt(meta.published_at, now)}` : ''"
      :coverage="guide.status === 'reviewed' ? '摘要已核对' : partial ? '摘要只核对了一部分' : '只收录了原图'" :reviewed="guide.status === 'reviewed' || !!partial"
      :checked="guide.reviewed_at || partial || (guide.status === 'reviewed' ? catalog.reviewed_at : '')" :updated="!!source?.summary_changed" />
    <Notice v-if="guide.newer_source" tone="warning" title="作者发布了更新的版本"><OutLink v-if="newer" :href="newer">{{ guide.newer_source.title }}</OutLink><template v-else>{{ guide.newer_source.title }}</template>，发布于 {{ readAt(guide.newer_source.published_at, now) }}。下面的摘要仍按旧版原图整理。</Notice>
    <Notice v-if="guide.source_conflict" tone="warning">原帖的版本还没有核对清楚，这里保留之前核对过的内容。</Notice>
    <Notice v-if="guide.status !== 'reviewed'" :title="partial ? '只有一部分内容整理成了文字' : '还没有整理成文字'">{{ partial ? '' : `请直接看原图，第 ${guide.pages.join('、')} 页是这个角色。` }}{{ guide.gap_note }}<span v-for="[label, url] in supplementLinks(guide)" :key="url" class="ml-2"><OutLink :href="url">{{ label }}</OutLink></span></Notice>
    <dl v-if="summarised" class="border-t"><div v-for="section in guide.sections" :key="section.key" class="grid gap-x-6 gap-y-1.5 border-b py-3.5 sm:grid-cols-[6rem_minmax(0,1fr)]">
      <dt class="flex items-baseline justify-between gap-x-3 sm:flex-col sm:justify-start"><span class="font-semibold">{{ section.title }}</span><span class="text-muted-foreground text-[13px] font-normal"><OutLink v-if="original && (!source || source.summary_changed || !hasPage(section))" :href="original" class="pointer-coarse:min-h-11 pointer-coarse:items-center">原帖第 {{ section.pages.join('、') }} 页</OutLink><button v-else-if="source && hasPage(section)" type="button" class="hover:text-foreground focus-visible:ring-ring/50 rounded-sm underline underline-offset-4 outline-none focus-visible:ring-3 pointer-coarse:min-h-11" @click="showPage(section)">原图第 {{ section.pages.join('、') }} 页</button></span></dt>
      <dd class="flex min-w-0 flex-col gap-2">
        <ul v-if="section.items.length" class="flex flex-col gap-2"><li v-for="(item, index) in section.items" :key="index" class="leading-7"><template v-for="(token, place) in tokenizeNteGuide(item, section.key, guide.name)" :key="place"><span v-if="token.entity" class="font-medium whitespace-nowrap"><Thumb v-if="token.icon" :candidates="[token.icon]" :name="token.name" :glyph="section.key === 'skills'" class="mr-1 size-6 align-middle text-xs" />{{ token.text }}</span><template v-else>{{ token.text }}</template></template></li></ul>
        <p v-else class="text-muted-foreground">还没有整理成文字。</p>
        <details v-if="section.note"><summary class="text-muted-foreground cursor-pointer text-[13px]">适用条件与说明</summary><p class="mt-1 max-w-prose">{{ section.note }}</p></details>
      </dd>
    </div></dl>
    <section ref="pictures" aria-label="原图与来源" class="scroll-mt-20">
      <div class="flex flex-wrap items-center justify-between gap-2"><h4 class="font-semibold">原图与来源</h4><Button v-if="isAdmin" size="sm" variant="outline" :disabled="loading" @click="read(true)"><RefreshCwIcon data-icon="inline-start" />{{ loading ? '正在读取' : '刷新原帖' }}</Button></div>
      <p class="text-muted-foreground mt-1 text-[13px]"><OutLink v-if="original" :href="original">{{ meta.title }}</OutLink><template v-else>{{ meta?.title || '没有来源链接' }}</template>，作者{{ meta?.author || '未提供' }}，保留署名和水印。{{ source?.fetched_at ? `读取于 ${readAt(source.fetched_at, now)}` : '' }}{{ source?.edited_at ? `，原帖编辑于 ${readAt(source.edited_at, now)}` : '' }}</p>
      <p v-if="earlier" class="text-[13px]">更早的来源：<OutLink :href="earlier">{{ previous.title }}</OutLink></p>
      <p v-if="loading && !source" role="status" class="text-muted-foreground flex items-center gap-2 py-4"><Spinner />正在读取原图</p>
      <Notice v-if="sourceNote" class="mt-2" :tone="error || source?.error ? 'warning' : 'info'">{{ sourceNote }}</Notice>
      <template v-if="images.length">
        <div class="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2"><ToggleGroup :model-value="String(page)" type="single" variant="outline" size="sm" class="flex-wrap" aria-label="原图的页码" @update:model-value="value => { if (value) page = Number(value) }"><ToggleGroupItem v-for="(url, index) in images" :key="index" :value="String(index + 1)" :aria-label="`第 ${index + 1} 页`" class="px-3">{{ index + 1 }}</ToggleGroupItem></ToggleGroup><span class="text-muted-foreground text-[13px]">共 {{ images.length }} 页，{{ guide.name }}在第 {{ guide.pages.join('、') }} 页</span><OutLink v-if="picture" :href="picture" class="text-[13px] pointer-coarse:min-h-11 pointer-coarse:items-center">打开大图</OutLink></div>
        <Picture v-if="picture" :candidates="[picture]" :alt="`${meta?.title || guide.name}，第 ${page} 页`" class="mt-3 h-auto max-w-full rounded-md"><p class="text-muted-foreground mt-3 border-y py-6">原图暂时打不开，请看来源链接。</p></Picture>
        <p v-else class="text-muted-foreground mt-3 border-y py-6">原图暂时打不开，请看来源链接。</p>
      </template>
      <p v-else-if="!loading" class="text-muted-foreground mt-2">还没有取得原图，可以打开原帖查看。</p>
      <details v-if="source?.paragraphs?.length" class="mt-3"><summary class="cursor-pointer font-medium">原帖文字</summary><p v-for="(paragraph, index) in source.paragraphs" :key="index" class="mt-2 max-w-prose leading-relaxed [overflow-wrap:anywhere]">{{ paragraph }}</p></details>
    </section>
  </article>
</template>
