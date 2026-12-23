<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { requestResponse } from '../../../http-client.js'
import { guideSourceUrl } from '../../../wuwa-guides.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Notice from '@/components/Notice.vue'
import OutLink from '@/components/OutLink.vue'
import { useGame } from '../use-game.js'
import { timeText } from './guides.js'

/** What the public search found for one character form. Administrators can search again and choose the post to summarise. */
const props = defineProps({ characterId: { type: String, required: true }, name: { type: String, default: '' }, attribute: { type: String, default: '' }, sources: { type: Array, default: () => [] } })
const emit = defineEmits(['guide'])
const { isAdmin } = useGame()
const result = ref(null), loading = ref(false), error = ref('')
let generation = 0, controller
const known = computed(() => new Set(props.sources.map(source => String(source.id))))
const posts = computed(() => (result.value?.candidates || []).filter(post => guideSourceUrl(post.url)))
const identity = () => JSON.stringify([props.characterId, props.name, props.attribute])
function cancel() { generation++; controller?.abort() }
async function request(check = false, post = null) {
  cancel()
  if (!props.name) return
  const current = generation, owner = identity(), query = { character_id: props.characterId, name: props.name, attribute: props.attribute }
  controller = new AbortController(); loading.value = true; error.value = ''
  try {
    const response = await requestResponse('/api/wuwa/guides/updates' + (post ? '/extract' : check ? '' : '?' + new URLSearchParams(query)), { signal: controller.signal, ...(check && { method: 'POST', body: post ? { ...query, post_id: post } : query }) })
    if (!response.ok) throw new Error()
    const data = await response.json()
    if (current !== generation || owner !== identity()) return
    // The same form may be stored under another spelling of its name, so only its number counts.
    if (String(data.character_id) !== query.character_id || !Array.isArray(data.candidates)) throw new Error()
    result.value = data
    const guide = data.active_guide
    if (guide && String(guide.id) === query.character_id && Array.isArray(guide.sections) && Array.isArray(guide.sources)) emit('guide', guide)
  } catch (failure) { if (current === generation && failure.name !== 'AbortError') error.value = `${check ? '检查' : '读取'}失败，保留上次的结果，请稍后重试。` }
  finally { if (current === generation) loading.value = false }
}
watch(identity, () => { result.value = null; error.value = ''; request() }, { immediate: true })
onBeforeUnmount(cancel)
const isActive = post => result.value?.active_guide?.sourceId === post.id
</script>
<template>
  <section v-if="name" class="border-t pt-3" aria-label="社区攻略更新">
    <div class="flex flex-wrap items-center justify-between gap-2"><h4 class="font-medium">社区里的新攻略</h4><Button v-if="isAdmin" size="sm" variant="outline" :disabled="loading" @click="request(true)"><Spinner v-if="loading" data-icon="inline-start" />{{ loading ? '正在检查' : '检查更新' }}</Button></div>
    <p class="text-muted-foreground text-[13px]"><template v-if="result?.checked_at">上次成功检查是 {{ timeText(result.checked_at) }}，有 {{ posts.filter(post => !known.has(post.id)).length }} 篇还没有收录。</template><template v-else-if="!loading">还没有成功检查过，等待公共来源采集。</template>
      <template v-if="result?.background?.running">后台正在检查，结果会自动写入。</template><template v-else-if="result?.background?.last_run_at">后台检查于 {{ timeText(result.background.last_run_at) }}。</template>
      <template v-if="result?.busy">这次没有重新检查，显示已有的结果。</template><template v-if="result?.deferred">距离上次检查不到 30 秒，显示已有的结果。</template>
      <template v-if="result?.checked_at && !posts.length && !error && !result.error">检索范围里没有找到匹配的攻略。</template>
      <template v-if="result?.active_guide">{{ result.active_guide.sections.every(section => section.status === 'reviewed') ? '已经生成并核对五项建议' : '已经生成提炼结果，没有核对的项目单独标注' }}，来自{{ result.active_guide.sources[0]?.author || '未署名的作者' }}。</template></p>
    <Notice v-if="error || result?.error || result?.extraction_error" class="mt-2">{{ [error || result?.error, result?.extraction_error].filter(Boolean).join(' ') }}</Notice>
    <details v-if="posts.length" class="mt-2" :open="!result?.active_guide"><summary class="cursor-pointer">检索到 {{ posts.length }} 篇</summary>
      <ul><li v-for="post in posts" :key="post.id" class="flex flex-wrap items-center gap-x-3 gap-y-1 border-b py-2"><div class="min-w-48 flex-1"><OutLink :href="guideSourceUrl(post.url)" class="[overflow-wrap:anywhere] pointer-coarse:min-h-11 pointer-coarse:items-center">{{ post.title }}</OutLink><p class="text-muted-foreground text-[13px]">{{ [post.author, post.version ? `V${post.version}` : '版本未确认', post.kind === 'video' ? '视频，没有转写' : '图文', `发布于 ${timeText(post.published_at)}`, isActive(post) ? '当前提炼的来源' : known.has(post.id) ? '已收录' : '未收录，还没有核对'].filter(Boolean).join('，') }}</p></div><Button v-if="isAdmin && post.kind !== 'video'" size="sm" variant="outline" :disabled="loading" @click="request(true, post.id)">{{ isActive(post) ? '重新提炼' : '选择并提炼' }}</Button></li></ul>
    </details>
    <p class="text-muted-foreground mt-2 text-[13px]">只检索最新的 40 条相关结果{{ result?.limited ? '，后面还有结果没有读取' : '' }}。优先提炼轩儿的图文，其余按发布时间选择。正文和配图都保留出处。</p>
  </section>
</template>
