<script setup>
import { ref, shallowRef, shallowReactive } from 'vue'
import { gameVars } from '../src/dashboard.js'
import { theme } from '../src/theme.js'
import AppIcon from '../src/components/AppIcon.vue'
import ArchiveDashboard from '../src/components/ArchiveDashboard.vue'
import { previewFileData, readProfile } from './read-file.js'
import { archiveCovers, archiveIcons } from '../src/archive-games.js'
import arkIcon from '../public/game-icons/arknights-mark.svg?inline'
import railIcon from '../public/game-icons/star_rail-mark.svg?inline'
import '../src/motion.css'
import '../src/style.css'
import '../src/archive.css'

const games = {
  arknights:{ name:'明日方舟', cover:archiveCovers.arknights, icon:arkIcon },
  star_rail:{ name:'星穹铁道', cover:archiveCovers.star_rail, icon:railIcon },
}
const game = ref(location.hash==='#star_rail'?'star_rail':'arknights')
const icons=shallowReactive(Object.fromEntries(Object.entries(games).map(([id,g])=>[id,navigator.onLine ? archiveIcons[id] : g.icon])))
const trials=shallowReactive({arknights:null,star_rail:null})
const input=ref(), pending=shallowRef(null), busy=ref(false)
const uid=ref(''), category=ref(''), error=ref('')
function cancelFile() {
  pending.value=null
  uid.value=''
  category.value=''
  error.value=''
}
async function pick(event) {
  const file=event.target.files?.[0]
  event.target.value=''
  if (!file || busy.value) return
  cancelFile()
  busy.value=true
  try {
    const result=await previewFileData(game.value,file)
    pending.value=result
    if (result.ids.length===1) uid.value=result.ids[0]
  } catch(e) { error.value=e.message }
  finally { busy.value=false }
}
function startTrial() {
  if (!pending.value || !uid.value) return
  try {
    trials[game.value]=readProfile(game.value,pending.value.data,uid.value,category.value)
    cancelFile()
  } catch(e) { error.value=e.message }
}
function clearTrial() {
  cancelFile()
  trials[game.value]=null
}
function toggleTheme() {
  theme.value = theme.value==='dark'?'light':'dark'
  document.documentElement.dataset.theme=theme.value
}
function switchGame(id) {
  if (busy.value || id===game.value) return
  cancelFile()
  game.value=id
  window.scrollTo(0,0)
}
</script>
<template>
  <main class="archive-preview game-theme" :style="gameVars(game)">
    <header class="preview-heading">
      <div class="preview-brand"><b>游戏管家</b><span>抽卡档案 · 交互预览</span></div>
      <nav class="segmented" aria-label="切换游戏">
        <button v-for="(g,id) in games" :key="id" :class="{active:id===game}" :aria-pressed="id===game" :disabled="busy" @click="switchGame(id)">
          <img :src="icons[id]" alt="" width="23" height="23" referrerpolicy="no-referrer" style="border-radius:6px" @error="icons[id]=g.icon">{{ g.name }}
        </button>
      </nav>
      <input type="file" ref="input" hidden accept=".json,application/json" aria-label="离线试读文件" @change="pick"/>
      <button class="ui-button small-button" :disabled="busy" @click="input.click()">{{ busy?'正在读取':'试读 JSON' }}</button>
      <button class="icon-button" aria-label="切换明暗主题" @click="toggleTheme">
        <AppIcon :name="theme==='light'?'moon':'sun'"/>
      </button>
    </header>
    <section v-if="pending || error || trials[game]" class="trial" aria-live="polite">
      <div v-if="pending" class="trial-row">
        <b>试读{{ games[game].name }}记录</b>
        <label v-if="!pending.ids.length">游戏 UID <input v-model.trim="uid" inputmode="numeric" maxlength="20" placeholder="填写本次角色的 UID" /></label>
        <label v-else-if="pending.ids.length>1">游戏 UID
          <select v-model="uid"><option disabled value="">选择游戏 UID</option><option v-for="id in pending.ids" :key="id">{{ id }}</option></select>
        </label>
        <span v-else>UID {{ uid }}</span>
        <label v-if="game==='arknights'">缺少分类时
          <select v-model="category"><option value="">分池统计</option><option value="normal">标准寻访</option><option value="classic">中坚寻访</option></select>
        </label>
        <button class="ui-button primary" :disabled="!uid" @click="startTrial">查看统计</button>
        <button class="ui-button" @click="cancelFile">取消</button>
      </div>
      <div v-if="error" class="trial-row"><span role="alert">{{ error }}</span><button v-if="!pending" class="ui-button" @click="cancelFile">关闭</button></div>
      <div v-if="trials[game] && !pending" class="trial-row">
        <b>正在试读本机文件</b>
        <span>只在当前页面计算，未上传或写入档案。{{ trials[game].warning }}</span>
        <button class="ui-button small-button" @click="clearTrial">清除并返回演示</button>
      </div>
      <small v-else-if="pending">仅查看所选 UID，文件留在浏览器内。试读成功后会替换本款游戏之前的试算。</small>
    </section>
    <KeepAlive>
      <ArchiveDashboard :key="game" :game-id="game" :cover-url="games[game].cover" :sample-profile="trials[game]" demo-only />
    </KeepAlive>
    <footer>演示使用合成记录，插图从游戏官方图源加载。断网仍可试读本机 JSON，试读时隐藏角色图，关闭页面即清空。</footer>
  </main>
</template>
<style scoped>
.archive-preview { width:min(1180px,calc(100% - 48px)); margin:auto; padding-bottom:24px; min-width:0 }
.preview-heading,.preview-brand,.preview-heading nav button { display:flex; align-items:center; gap:10px }
.preview-heading { padding-block:18px; justify-content:space-between; flex-wrap:wrap }
.preview-heading .preview-brand { flex:1; white-space:nowrap }
.preview-brand b { font-size:20px; letter-spacing:-.03em }
.preview-brand span,footer { color:var(--text-muted); font-size:13px }
.preview-heading .segmented { padding:4px; border-radius:16px; background:var(--control-track) }
.preview-heading nav button { background:transparent; border:none; color:var(--text-body); padding:8px 14px; border-radius:12px; font-size:14px; font-weight:550 }
.preview-heading nav button.active { background:var(--card-bg); color:var(--game-accent); box-shadow:var(--card-shadow) }
.preview-heading img { border-radius:7px }
.trial { display:grid; gap:10px; margin-bottom:14px; padding:14px 18px; background:var(--card-bg); border:1px solid var(--border); border-radius:var(--radius-tile); color:var(--text); font-size:14px; line-height:1.6; overflow-wrap:anywhere }
.trial-row { display:flex; flex-wrap:wrap; align-items:center; gap:12px }
.trial :is(input,select) { max-width:100%; color:inherit; font:inherit; padding:7px 9px; border:1px solid var(--border); border-radius:9px; background:var(--card-bg) }
.trial small,.trial span { color:var(--text-muted) }
.trial-row > button:last-child:first-of-type { margin-left:auto }
.trial [role=alert] { color:var(--text) }
footer { text-align:center; margin-top:24px }
@media(max-width:510px){.preview-brand span {display:none}.trial-row {gap:8px}.trial { padding:12px }}
@media(max-width:650px) {
  .archive-preview { width:calc(100% - 24px) }
  .preview-heading { padding:10px 0 }
  .preview-heading .segmented { order:3; width:100% }
  .preview-heading nav button { flex:1; justify-content:center; padding:7px 8px; gap:7px }
  .preview-brand {gap:8px}
  .preview-brand b {font-size:17px}
  .preview-brand span {font-size:12px}
}
</style>
