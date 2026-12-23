<script setup>
import { computed, ref, watch } from 'vue'
import { getWuwaGuide, guideSections, guideSourceUrl, guideVersion } from '../../../wuwa-guides.js'
import { guideIcon } from '../../../wuwa-icons.js'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import GuideFit from '@/tools/GuideFit.vue'
import GameIcon from './GameIcon.vue'
import GuideText from './GuideText.vue'
import GuideUpdates from './GuideUpdates.vue'
import { guideView, reviewText } from './guides.js'

/** The public guide of one character form, with the source of every part. In a character's own panel (`inSheet`) the name already stands above it. */
const props = defineProps({ characterId: { type: String, required: true }, characterName: { type: String, default: '' }, attribute: { type: String, default: '' }, roles: { type: Array, default: () => [] }, inSheet: Boolean })
const update = ref(null), original = computed(() => getWuwaGuide(props.characterId)), view = computed(() => guideView(props.characterId, update.value)), guide = computed(() => view.value.guide)
watch(() => props.characterId, () => { update.value = null }, { flush: 'sync' })
function receive(value) { if (value && String(value.id) === props.characterId) update.value = value }
</script>
<template>
  <article class="flex flex-col gap-5" aria-label="角色培养攻略">
    <template v-if="guide">
      <header v-if="!inSheet" class="flex items-center gap-3"><GameIcon size="lg" :src="guideIcon(characterId, guide.name)" :name="guide.name" /><div><h3 class="title text-xl">{{ guide.name }}</h3><p class="text-muted-foreground">{{ guide.attribute || '属性未标注' }}</p></div></header>
      <GuideFit game="wuthering_waves" :guide="guide" :roles="roles" v-bind="view.fit" :updated="!!view.draft" />
      <section v-for="section in guide.sections" :key="section.key" class="border-t pt-4">
        <div class="flex flex-wrap items-baseline justify-between gap-x-3"><h4 class="text-base font-bold">{{ guideSections[section.key] }}</h4><span class="text-[13px]" :class="section.status === 'reviewed' ? 'text-ok' : 'text-muted-foreground'">{{ reviewText(section.status) }}</span></div>
        <GuideText v-if="section.text" class="mt-1" :text="section.text" :section="section.key" :character-id="characterId" /><p v-else class="text-muted-foreground mt-1">还没有这项建议。</p>
        <p v-if="section.note" class="text-muted-foreground mt-1 text-[13px]">{{ section.note }}</p>
        <p v-if="view.sourceOf(section) || section.locator" class="text-muted-foreground mt-1 text-[13px]">{{ [view.sourceOf(section) && guideVersion(view.sourceOf(section)), view.sourceOf(section)?.author, section.locator && `出处是${section.locator}`].filter(Boolean).join('，') }}<OutLink v-if="guideSourceUrl(view.sourceOf(section)?.url)" :href="guideSourceUrl(view.sourceOf(section).url)" class="ml-2">查看原帖</OutLink></p>
      </section>
      <p class="text-muted-foreground text-[13px]">{{ view.note }}{{ guide.extractionNote }}</p>
      <details class="border-t pt-3"><summary class="cursor-pointer font-medium">参考资料（{{ guide.sources.length }} 篇）</summary><ul><li v-for="source in guide.sources" :key="source.id" class="border-b py-2"><OutLink v-if="guideSourceUrl(source.url)" :href="guideSourceUrl(source.url)" class="pointer-coarse:min-h-11 pointer-coarse:items-center">{{ source.title }}</OutLink><span v-else>{{ source.title }}</span><p class="text-muted-foreground text-[13px]">{{ [guideVersion(source), source.author, `发布于 ${source.publishedAt || '未提供的时间'}`].filter(Boolean).join('，') }}</p></li></ul></details>
    </template>
    <Notice v-else title="还没有收录这个角色形态的攻略">不会套用同名角色的资料。社区里有新攻略时，会列在下面。</Notice>
    <details v-if="view.draft" class="border-t pt-3"><summary class="cursor-pointer font-medium">新攻略的提炼结果，还没有核对</summary>
      <p class="text-muted-foreground mt-2 text-[13px]">已经核对过的建议保持不变。下面由新帖自动提炼，请对照原帖。</p>
      <section v-for="section in view.draft.sections" :key="section.key" class="border-b py-3"><h4 class="font-medium">{{ guideSections[section.key] }}<span class="text-muted-foreground ml-2 text-[13px] font-normal">{{ reviewText(section.status) }}</span></h4><GuideText v-if="section.text" :text="section.text" :section="section.key" :character-id="characterId" /><p v-if="section.note" class="text-muted-foreground text-[13px]">{{ section.note }}</p><p class="text-muted-foreground text-[13px]">{{ section.locator ? `出处是${section.locator}。` : '还没有识别到明确的出处。' }}</p></section>
      <p class="mt-2 flex flex-wrap gap-x-4 gap-y-1"><template v-for="source in view.draft.sources" :key="source.id"><OutLink v-if="guideSourceUrl(source.url)" :href="guideSourceUrl(source.url)">{{ source.title }}，{{ guideVersion(source) }}</OutLink></template></p>
    </details>
    <GuideUpdates :character-id="characterId" :name="original?.name || characterName" :attribute="original?.attribute || attribute" :sources="guide?.sources || []" @guide="receive" />
  </article>
</template>
