<script setup>
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'
import { requestJson } from '../http-client.js'
import { displayBeijing } from '../time.js'

const data = ref(null), failed = ref(false)
const names = { nte:'异环', endfield:'终末地', wuthering_waves:'鸣潮' }
const labels = { ok:'正常', unknown:'待确认', warning:'需处理', disabled:'未启用' }
const rows = computed(() => data.value ? [
  ...Object.entries(data.value.games || {}).map(([game, item]) => ({ ...item, name: names[game] || game,
    message: item.issues?.join(' · ') || (item.state === 'ok' ? '日历检查通过' : '等待采集检查') })),
  { ...data.value.queue, name: 'QQ 群通知' }, { ...data.value.backup, name: '每日备份' }
] : [])
const alerts = computed(() => rows.value.filter(item => item.state === 'warning'))
const controller = new AbortController()
let timer
async function read() {
  try {
    data.value = await requestJson('/api/admin/dashboard-status', {signal: controller.signal})
    failed.value = false
  } catch { failed.value = true }
  if (!controller.signal.aborted) timer = setTimeout(read, 120000)
}
onMounted(read)
onBeforeUnmount(() => { controller.abort(); clearTimeout(timer) })
</script>

<template>
  <details v-if="data || failed" class="checks cap-card" :class="{ attention: alerts.length || failed }">
    <summary>运行检查 <span role="status">{{ failed ? '暂时无法更新' : alerts.length ? alerts.map(r=>r.name).join('、') + ' 需处理' : rows.some(r=>r.state==='unknown') ? '有待确认项' : '未发现异常' }}</span></summary>
    <div class="check-list">
      <div v-for="row in rows" :key="row.name">
        <strong>{{ row.name }}</strong>
        <span :class="row.state">{{ labels[row.state] }}</span>
        <p>{{ row.message }}</p>
        <p v-if="row.recovery">{{ row.recovery }}</p>
        <small v-if="row.checked_at">{{ displayBeijing(row.checked_at) }}</small>
      </div>
    </div>
    <small>仅管理员可见 · 每两分钟检查一次。备份显示最近任务结果，QQ群通知显示最近拉取时间。</small>
  </details>
</template>

<style scoped>
.checks { margin: 0 0 14px; padding: 12px 16px; font-size: 13px; }
summary { cursor:pointer; font-weight:600 }
summary span,.check-list span { margin-left:10px; font-weight:500 }
.check-list { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,165px),1fr)); gap:14px; margin:18px 0; }
p,small,summary span { color:var(--text-muted); line-height:1.6 }
p { margin:6px 0 }
.attention { border-color:#cc8d32 }
.warning,.attention summary span { color:var(--warning, #a56a1f) }
.ok { color:var(--success, #13825e) }
</style>
