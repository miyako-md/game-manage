<script setup>
import { computed,ref,watch,onMounted,onBeforeUnmount } from 'vue'
import { isCloudMode, requestResponse } from '../http-client.js'
import { wuwaForms } from '../guide-fit.js'
import catalog from '../wuwa-guides-catalog.js'
import { characterLabel,characterId } from '../character-search.js'
import { filterGuides,ownedGuideRoles } from '../guide-search.js'
import WuwaGuide from './WuwaGuide.vue'
const props=defineProps({roles:{type:Array,default:()=>[]}})
const emit=defineEmits(['role'])
const search=ref(''), selected=ref(''),ownedOnly=ref(false)
const candidates=ref([]), checked=ref(''), unavailable=ref(false)
const controller = new AbortController()
onBeforeUnmount(()=>controller.abort())
onMounted(async()=>{
  if (!isCloudMode()) return
  try {
    const res=await requestResponse('/api/public/wuwa/guides/discovery',{signal:controller.signal})
    if (!res.ok) throw new Error()
    const data=await res.json()
    candidates.value=data.new_posts.filter(item=>/^https:\/\/gachage\.win\/zh\/wuwa\/characters\/[a-z0-9-]+\/$/.test(item?.url))
    checked.value=data.checked_at ? new Date(data.checked_at).toLocaleString('zh-CN') : ''
  } catch { unavailable.value=true }
})
const forms = [...catalog.guides, ...wuwaForms.filter(form => !catalog.guides.some(g => g.id === form.id))]
const available=computed(()=>forms.filter(guide=>!ownedOnly.value || ownedGuideRoles('wuthering_waves',guide,props.roles).length))
const guides=computed(()=>filterGuides('wuthering_waves',available.value,search.value))
const guide=computed(()=>guides.value.find(guide=>guide.id===selected.value))
const owned=computed(()=>guide.value?ownedGuideRoles('wuthering_waves',guide.value,props.roles):[])
watch(search,()=>{selected.value=''}, {flush:'sync'})
</script>
<template>
  <section class="wuwa-guide-browser" aria-label="鸣潮公开攻略搜索">
    <div class="wuwa-filters"><input type="search" aria-label="搜索攻略角色" placeholder="名称、别名、拼音或首字母" :value="search" @input="search=$event.target.value" /><label><input type="checkbox" v-model="ownedOnly" />只看已拥有</label><span>{{ guides.length }} 个角色形态</span></div>
    <details v-if="isCloudMode()" class="wuwa-muted">
      <summary>社区新帖 · {{ candidates.length }} 篇待核对</summary>
      <p>{{ unavailable ? '暂时无法读取新帖' : checked ? '上次检查 ' + checked : '尚无检查记录' }} · 未核对的资料不会覆盖现有攻略。</p>
      <p v-for="item in candidates" :key="item.url"><a :href="item.url" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">{{ item.title }} ↗</a></p>
    </details>
    <p v-if="!guides.length" class="wuwa-muted">没有匹配攻略；该形态缺少攻略时不会套用同名角色资料。</p>
    <nav class="guide-candidates" aria-label="攻略角色候选"><button v-for="item in guides" :key="item.id" type="button" class="ui-button small-button" :aria-label="`查看${characterLabel('wuthering_waves',item)}攻略`" :aria-pressed="selected===item.id" @click="selected=item.id">{{ characterLabel('wuthering_waves',item) }}<template v-if="item.name === '漂泊者'"> · #{{ item.id }}</template><template v-else-if="item.attribute"> · {{ item.attribute }}</template><template v-if="item.pending"> · 社区资料</template></button></nav>
    <template v-if="guide"><button v-for="role in owned" :key="characterId(role)" type="button" class="ui-button small-button" :aria-label="`查看本人${characterLabel('wuthering_waves',role)}`" @click="emit('role',role)">查看本人 {{ characterLabel('wuthering_waves',role) }} 面板</button><WuwaGuide :roles="roles" :character-id="guide.id" :character-name="guide.name" :attribute="guide.attribute" /></template>
  </section>
</template>
<style scoped>
.wuwa-guide-browser{margin:16px 0}
.wuwa-filters{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;margin-bottom:12px;font-size:13px;color:var(--text-body)}
.wuwa-filters input[type=search]{flex:1 1 220px;min-width:0;min-height:38px;padding:7px 13px;border:1px solid var(--border);border-radius:var(--radius-control);background:var(--card-bg);box-shadow:var(--btn-shadow);color:var(--text);font-size:13px}
.wuwa-filters label{display:inline-flex;align-items:center;gap:6px}
.wuwa-filters>span{margin-left:auto;color:var(--text-muted);font-size:12px}
.guide-candidates{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0;max-height:220px;overflow:auto}
.guide-candidates .ui-button.small-button[aria-pressed=true]{background:var(--accent-soft);border-color:transparent;color:var(--accent);font-weight:600}
.wuwa-guide-browser>button{margin:0 8px 8px 0}
</style>
