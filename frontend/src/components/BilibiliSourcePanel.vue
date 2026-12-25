<script setup>
import { requestResponse } from '../http-client.js'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { formatTime } from '../dashboard.js'
import { safeUrl } from '../calendar.js'
import InfoHint from './InfoHint.vue'
import MenuSelect from './MenuSelect.vue'
import BilibiliLoginPanel from './BilibiliLoginPanel.vue'
const props = defineProps({ gameId: { type: String, default: '' } })
const emit = defineEmits(['collected'])
const sources = ref([]), rows = ref([]), error = ref(''), login = ref(false), showLogin = ref(false)
const account = ref({}), selected = ref(''), decision = ref('accepted'), busy = ref(false)
const visible = computed(() => sources.value.filter(s => !props.gameId || s.game_id === props.gameId))
const isVisible = game => visible.value.some(s => s.game_id === game)
const filtered = computed(() => rows.value.filter(r => !decision.value || r.decision === decision.value))
const STATUS_ERROR = '无法读取B站来源状态'
const SOURCE_NAMES = { wuthering_waves: '鸣潮', nte: '异环', endfield: '终末地' }
let timer, stopped = false, wasRunning = false, latestLoad = 0
async function request(path, options = {}) {
  const r = await requestResponse(path, { ...options, headers: { 'Content-Type': 'application/json', 'X-Game-Assistant': '1' } })
  let data = null
  try { data = await r.json() } catch { /* Never show a non-JSON error page, such as a proxy's. */ }
  if (!r.ok) throw new Error(typeof data?.detail === 'string' && data.detail ? data.detail : '操作失败，请稍后重试')
  return data
}
async function load() {
  // Only the newest read may update the panel and schedule the next poll, so
  // a refresh during a timer read cannot leave two polling loops running.
  const run = ++latestLoad
  clearTimeout(timer)
  try {
    const data = await request('/api/sources/bilibili')
    if (stopped || run !== latestLoad) return
    if (error.value === STATUS_ERROR) error.value = ''
    sources.value = data.sources; login.value = data.login.configured; account.value = data.login
    const running = data.sources.some(s => s.running), finished = wasRunning && !running
    wasRunning = running
    if (finished) { emit('collected'); if (selected.value) await audit(selected.value) }
  } catch { if (!stopped && run === latestLoad) error.value = STATUS_ERROR }
  finally { if (!stopped && run === latestLoad) timer = setTimeout(load, wasRunning ? 2500 : 30000) }
}
async function refresh(game, backfill) {
  busy.value = true; error.value = ''
  try {
    await request(`/api/sources/bilibili/${game}/refresh?backfill=${backfill}`, { method: 'POST' })
    wasRunning = true; await load()
  } catch (e) { error.value = e.message }
  finally { busy.value = false }
}
async function audit(game) {
  try {
    const data = await request(`/api/sources/bilibili/${game}/audit`)
    // Moving to another game's page while the answer was on its way must not bring this list along.
    if (isVisible(game)) { selected.value = game; rows.value = data.rows }
  }
  catch { error.value = '无法读取筛选记录' }
}
// LocalApp.vue keeps this panel across the overview and the game pages, so a list goes once its game is no longer shown.
watch(() => props.gameId, () => { if (selected.value && !isVisible(selected.value)) { selected.value = ''; rows.value = [] } })
async function accountChanged(value) { if (value) { account.value = value; login.value = value.configured } await load() }
onMounted(load)
onUnmounted(() => { stopped = true; clearTimeout(timer) })
</script>

<template>
  <details v-if="visible.length" class="bili-panel" aria-label="B站官方动态来源">
    <summary class="bili-head"><h2>更多信息 · B站官方动态</h2></summary>
    <div class="bili-body">
      <div class="bili-intro">
        <span class="eyebrow">收录范围</span>
        <InfoHint text="收录官方图文通知与社区资讯；带明确日期的活动会加入日历。" />
      </div>
      <p v-if="error" role="alert" class="bili-alert">{{ error }}</p>
      <div v-for="s in visible" :key="s.uid" class="bili-status">
        <div class="bili-status-head">
          <strong>{{ SOURCE_NAMES[s.game_id] || s.game_id }} · UID {{ s.uid }}</strong>
          <span v-if="s.running" class="chip">同步中…</span>
        </div>
        <p :class="{ warning: s.status === 'error' }" role="status" class="status-line">{{ s.message || '等待首次同步' }} · 已读取 {{ s.pages || 0 }} 页</p>
        <dl class="kv-list cols-2 bili-kv">
          <div><dt>已保存</dt><dd>{{ s.total }} 条</dd></div>
          <div><dt>收入资讯</dt><dd>{{ s.article_count ?? s.accepted }} 条</dd></div>
          <div><dt>历史回补</dt><dd>{{ s.history_complete ? '近 60 天已回补' : '近 60 天待回补' }}</dd></div>
          <div v-if="s.last_success"><dt>最近同步</dt><dd>{{ formatTime(s.last_success) }}</dd></div>
          <div v-if="s.next_retry && s.next_retry * 1000 > Date.now()"><dt>下次可同步</dt><dd>{{ formatTime(s.next_retry * 1000) }}</dd></div>
        </dl>
        <div class="bili-actions">
          <button :disabled="busy || s.running" class="ui-button small-button" @click="refresh(s.game_id, false)">刷新数据</button>
          <button :disabled="busy || s.running" class="ui-button small-button" @click="refresh(s.game_id, true)">回补历史</button>
          <button class="ui-button ghost small-button" @click="audit(s.game_id)">查看筛选记录</button>
        </div>
      </div>
      <div class="login-row">
        <button type="button" class="text-link" @click="showLogin = !showLogin">{{ login ? '更新 B 站登录' : '登录 B 站账号' }}</button>
      </div>
      <BilibiliLoginPanel v-if="showLogin" :account="account" @account-changed="accountChanged" @close="showLogin=false" />
      <div v-if="selected" class="bili-audit">
        <div class="toolbar">
          <span class="audit-filter-label">
            筛选记录
            <MenuSelect v-model="decision" label="筛选记录" :options="[{ value: 'accepted', label: '游戏内通知' }, { value: 'excluded', label: '已过滤动态' }, { value: '', label: '全部' }]" />
          </span>
        </div>
        <p v-if="!filtered.length" class="muted bili-empty">暂无符合条件的动态</p>
        <article v-for="r in filtered" :key="r.id">
          <a v-if="safeUrl(r.url)" :href="safeUrl(r.url)" target="_blank" rel="noopener noreferrer" class="audit-title">{{ r.title || '无文字动态' }} ↗</a>
          <div class="audit-meta">
            <span class="chip">{{ r.reason_text }}</span>
            <span class="audit-date">{{ formatTime(r.published_at) }}</span>
          </div>
          <p v-if="r.time_evidence?.length" class="audit-evidence">日期依据：{{ r.time_evidence.map(t => t.text).join('；') }}</p>
          <details>
            <summary>查看原文</summary>
            <p class="original">{{ r.body || '无文字内容' }}</p>
          </details>
        </article>
      </div>
    </div>
  </details>
</template>

<style scoped>
.bili-panel { margin-top:28px; padding:0 20px; background:var(--card-bg); border:1px solid var(--card-border); border-radius:var(--radius-card); box-shadow:var(--card-shadow); font-size:13px; color:var(--text); }
/* Always open: the source status and its controls are what this card is for. */
.bili-head { display:flex; flex-wrap:wrap; align-items:center; gap:4px 10px; min-height:56px; cursor:pointer; }
.bili-head h2 { margin:0; color:var(--text); font-size:15px; font-weight:600; }
.bili-body { padding-bottom:14px; }
.bili-intro { display:flex; align-items:center; gap:2px; margin-bottom:8px; }
.bili-alert { margin:0 0 8px; color:var(--warning-text); }
.muted { color:var(--text-muted); }
.bili-status { padding:14px 16px; margin-top:8px; border-radius:var(--radius-tile); background:var(--surface-soft); }
.bili-status-head { display:flex; align-items:center; gap:8px; }
.bili-status-head strong { font-size:14px; font-weight:600; }
.status-line { margin:4px 0 0; color:var(--text-muted); }
.status-line.warning { color:var(--warning-text); }
.bili-kv { margin:6px 0 0; }
.bili-actions { display:flex; flex-wrap:wrap; gap:8px; margin-top:8px; }
.login-row { display:flex; align-items:center; gap:6px; margin-top:12px; }
.bili-login { max-width:480px; margin-top:10px; }
.bili-audit { margin-top:14px; max-height:650px; overflow:auto; }
.bili-audit .toolbar { margin:0 0 6px; }
.audit-filter-label { display:flex; align-items:center; gap:8px; color:var(--text-muted); }
.bili-empty { padding:6px 0; }
.bili-audit article { padding:9px 0; border-bottom:1px solid var(--border); }
.audit-title { color:var(--accent); font-weight:500; text-decoration:none; }
@media(hover:hover) and (pointer:fine) { .audit-title:hover { text-decoration:underline; } }
.audit-meta { display:flex; align-items:center; gap:8px; margin-top:4px; }
.audit-date { margin-left:auto; color:var(--text-faint); font-size:12px; }
.audit-evidence { margin:4px 0 0; color:var(--text-muted); font-size:12px; }
.bili-audit details { margin-top:6px; }
.original { margin:4px 0 0; white-space:pre-wrap; overflow-wrap:anywhere; line-height:1.6; color:var(--text-muted); font-size:13px; }
</style>
