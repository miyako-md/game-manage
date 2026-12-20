<script setup>
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue'
import batch from '../../../src/game_assistant/guide_batch.json' with { type:'json' }
import reviews from '../../../src/game_assistant/guide_image_reviews.json' with { type: 'json' }
import catalog from '../../../src/game_assistant/endfield_guides.json' with { type: 'json' }
import covers from '../../../src/game_assistant/guide_icons.json' with { type:'json' }
import artwork from '../endfield-icon-catalog.js'
import { profileReport, rows } from '../endfield-reports.js'
import { normalizeSearch } from '../character-search.js'
import { filterGuides } from '../guide-search.js'
import { requestResponse } from '../http-client.js'
import { safeExternalUrl } from '../endfield-tools-api.js'
import { displayBeijing } from '../time.js'
import GuideFit from './GuideFit.vue'

const props = defineProps({ cloud:Boolean, payload:Object, operatorId:String, detail:Object })
const roles = computed(() => rows(profileReport(props.payload).training?.items).map(role =>
  props.detail?.weapon && String(role.id) === props.operatorId ? {...role, weapon:props.detail.weapon} : role))
const names = guide => [guide.name, ...(guide.aliases || [])].map(normalizeSearch)
const owned = guide => roles.value.some(role => names(guide).includes(normalizeSearch(role.name)))
const focused = computed(() => props.operatorId &&
  (roles.value.find(role => String(role.id) === props.operatorId)?.name || props.detail?.name))
const current = ref(''), search = ref(''), onlyOwned = ref(false)
const available = computed(() => filterGuides('endfield',catalog.guides.filter(g => !onlyOwned.value || owned(g)),search.value))
watch([search,onlyOwned], () => { current.value='' })
const guide = computed(() => {
  if (current.value) return available.value.find(g => g.id === current.value)
  if (search.value) return available.value.length === 1 ? available.value[0] : null
  if (props.operatorId) return available.value.find(g => names(g).includes(normalizeSearch(focused.value)))
  return available.value.find(owned) || available.value[0]
})
const sheet = computed(() => reviews.find(r => r.game==='endfield' && r.id===guide.value?.id && r.name===guide.value?.name))
const cover = computed(() => covers.endfield[guide.value?.name] ||
  Object.values(artwork.roles).find(r => r.name===guide.value?.name)?.icon)
const labels = {weapons:'武器选择',teams:'配队分工',sets:'装备套装',stats:'装备属性',skills:'技能优先级'}
const reviewedBlocks = computed(() => {
  const row = batch.endfield.find(r => r.id===guide.value?.id && r.name===guide.value?.name)
  return row ? Object.keys(labels).filter(k => row.blocks[k]).map(k => ({
    ...row.blocks[k], title:labels[k], source:batch.sources[row.blocks[k].post],
  })) : []
})
const posts = ref([]), checkedAt = ref(''), discoveryFailed = ref(false)
const controller = new AbortController()
onBeforeUnmount(() => controller.abort())
onMounted(async () => {
  if (!props.cloud) return
  try {
    const response = await requestResponse('/api/public/endfield/guides', {method:'GET', signal:controller.signal})
    if (!response.ok) throw new Error()
    const data = await response.json()
    posts.value = rows(data.new_posts).filter(post => post?.title && safeExternalUrl(post.url))
    checkedAt.value = data.checked_at
  } catch { discoveryFailed.value = true }
})
</script>

<template>
  <div class="ef-guide-catalog">
    <div class="filters">
      <input v-model="search" type="search" aria-label="搜索干员攻略" placeholder="输入干员名称或别名" />
      <label><input v-model="onlyOwned" type="checkbox" />只看已拥有</label>
      <span>{{ available.length }} 篇攻略</span>
    </div>
    <nav v-if="available.length" aria-label="干员攻略列表">
      <button v-for="item in available" :key="item.id" type="button" class="ui-button small-button"
        :aria-pressed="guide?.id === item.id" @click="current=item.id">{{ item.name }}</button>
    </nav>
    <article v-if="guide">
      <h3><img v-if="cover" :key="cover" :src="cover" alt="" width="50" height="50"
        referrerpolicy="no-referrer" style="vertical-align:middle;object-fit:contain" @error="$event.target.hidden=true" />
        {{ guide.name }} · 培养攻略</h3>
      <p>{{ guide.advice }}</p>
      <GuideFit game="endfield" :guide="guide" :roles="roles" :checked="guide.checkedAt"
        :published="guide.updatedAt ? '资料更新于 ' + guide.updatedAt : ''"
        :version="'适用版本 · ' + guide.version" :source="guide.source" coverage="社区攻略摘要" reviewed />
      <div class="sources">
        <a v-if="safeExternalUrl(guide.url)" :href="guide.url" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">查看原帖 ↗</a>
        <a v-if="guide.teamUrl && guide.teamUrl !== guide.url && safeExternalUrl(guide.teamUrl)" :href="guide.teamUrl" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">配队出处 ↗</a>
      </div>
      <section v-if="reviewedBlocks.length" class="image-review">
        <h4>一图流 · {{ reviewedBlocks.length }} 项核对结果</h4>
        <p>核对日期 {{ batch.checked }}，各项以所列版本为准。</p>
        <div v-for="block in reviewedBlocks" :key="block.title" class="source-block">
          <b>{{ block.title }}</b>
          <p>{{ block.summary }}</p>
          <a :href="block.source.url" target="_blank" rel="noopener noreferrer" :title="block.source.title">
            {{ block.source.author }} · {{ block.source.version ? 'V'+block.source.version : '版本未确认' }} · 第 {{ block.page }} 页 ↗
          </a>
        </div>
      </section>
      <section v-if="sheet" class="image-review">
        <h4>一图流 · {{ sheet.author }} · {{ sheet.version ? 'V'+sheet.version : '版本未确认' }}</h4>
        <p>独立原帖核对于 {{ sheet.checked }}，与上方资料分开参考。</p>
        <template v-for="(block,key) in sheet.blocks" :key="key">
          <p v-if="key !== 'identity' && block.verified"><b>{{ block.title }} · 第 {{ block.page }} 页</b>　{{ block.summary }}</p>
        </template>
        <a v-if="safeExternalUrl(sheet.url)" :href="sheet.url" target="_blank" rel="noopener noreferrer">查看{{ sheet.title }} ↗</a>
      </section>
    </article>
    <p v-else-if="onlyOwned && !roles.length">暂无干员快照，请关闭“只看已拥有”浏览全部攻略。</p>
    <p v-else-if="focused && !search">暂未收录「{{ focused }}」的攻略，可选择其他干员。</p>
    <p v-else>{{ available.length ? '请选择要查看的干员。' : '没有匹配的攻略，可调整筛选条件或查看外部攻略。' }}</p>
    <details v-if="cloud">
      <summary>社区新帖 · {{ posts.length }} 篇待核对</summary>
      <p v-if="discoveryFailed">暂时无法读取新帖，已收录攻略仍可查看。</p>
      <p v-else>{{ checkedAt ? '上次检查 ' + displayBeijing(checkedAt) : '尚无检查记录' }} · 新帖不会自动替换已核对摘要。</p>
      <p v-for="post in posts" :key="post.url">
        <a :href="post.url" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">{{ post.title }} ↗</a>
        <small v-if="post.published_at"> {{ displayBeijing(post.published_at) }}</small>
      </p>
    </details>
  </div>
</template>

<style scoped>
.source-block{margin-top:10px;padding:12px;background:var(--hover-bg);border-radius:var(--radius-tile)}.source-block p{margin:4px 0}.source-block a{font-size:13px}
.image-review{border-top:1px solid var(--border);margin-top:14px;padding-top:12px;line-height:1.65}.image-review h4{margin:0}
.ef-guide-catalog { display:grid; min-width:0; gap:14px; margin-top:12px; color:var(--text); font-size:14px; overflow-wrap:anywhere }
.filters, nav, .sources { display:flex; flex-wrap:wrap; align-items:center; gap:8px }
.filters, details { color:var(--text-muted); font-size:13px }
.filters input[type=search] { flex:1; min-width:min(180px,100%); border:1px solid var(--border); background:var(--surface-soft); color:var(--text); padding:9px 12px; border-radius:var(--radius-control) }
.filters label { display:flex; align-items:center; gap:5px }
nav { max-height:144px; overflow:auto; padding:3px }
nav button[aria-pressed=true] { background:var(--game-tone,var(--accent-dim)); color:var(--game-accent,var(--accent)); box-shadow:inset 0 0 0 1px currentColor }
h3 { margin:0; font-size:16px }
p { line-height:1.75; margin:6px 0 }
a { color:var(--game-accent,var(--accent)); font-size:13px }
summary { cursor:pointer; padding:8px 0 }
</style>
