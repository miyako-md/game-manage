<script setup>
import { computed, ref, watch, onBeforeUnmount } from 'vue'
import { isCloudMode, requestJson } from '../http-client.js'
import { parseBeijingTime, DAY_MS } from '../calendar.js'

const props = defineProps({ event: { type: Object, required: true } })
const emit = defineEmits(['saved'])
const editable = computed(() => isCloudMode() && props.event.event_key && props.event.gameId &&
  !props.event.permanent && props.event.end_precision !== 'permanent' &&
  parseBeijingTime(props.event.start_at || props.event.start_date) != null)
const end = ref(''), busy = ref(false), error = ref(''), status = ref('')
let revision = 0
watch(() => [props.event.event_key, props.event.gameId, props.event.end_at], ([,, at], before) => {
  if (before && before[0] === props.event.event_key && before[1] === props.event.gameId && before[2] === at) return
  revision++
  busy.value = false
  error.value = status.value = ''
  const ms = parseBeijingTime(at)
  end.value = ms == null ? '' : new Date(ms + 8 * 3600000).toISOString().slice(0,16)
}, { immediate: true })
onBeforeUnmount(() => { revision++ })

async function save(reset = false) {
  const event = props.event
  if (!editable.value || busy.value) return
  error.value = status.value = ''
  const end_at = reset ? null : end.value + ':00+08:00'
  const start = parseBeijingTime(event.start_at || event.start_date)
  const finish = parseBeijingTime(end_at)
  if (!reset && finish == null) { error.value = '请填写有效的北京时间。'; return }
  if (!reset && start != null && finish <= start) { error.value = '截止时间须晚于活动开始时间。'; return }
  if (!reset && finish - start > 366 * DAY_MS) { error.value = '截止时间须在活动开始后 366 天内。'; return }
  const current = revision
  busy.value = true
  try {
    const result = await requestJson('/api/admin/calendar-override', {
      method:'POST', body:{game:event.gameId,event_key:event.event_key,end_at}, timeoutMs:15000,
    })
    if (current !== revision) return
    if (result?.ok !== true) throw new Error()
    status.value = reset ? '已恢复自动时间。' : '已保存公共截止时间。'
    emit('saved')
  } catch (e) {
    if (current !== revision || e.name === 'AbortError') return
    error.value = e.status === 403 ? '管理员权限或会话已失效。' :
      [404,409].includes(e.status) ? '活动已变更，请刷新日历后再试。' :
      e.status === 422 ? '请检查活动与截止时间。' : '未能确认保存结果，请先刷新日历核对。'
  } finally {
    if (current === revision) busy.value = false
  }
}
</script>

<template>
  <details v-if="editable" class="deadline-editor">
    <summary>管理员 · 修正截止时间</summary>
    <form @submit.prevent="save()">
      <p>此操作将修改所有用户看到的公共日历。请先核对官方公告。</p>
      <label>截止时间（北京时间）
        <input type="datetime-local" required :value="end" :disabled="busy" @input="end = $event.target.value" />
      </label>
      <div class="actions">
        <button class="ui-button small-button" type="submit" :disabled="busy || !end">保存公共时间</button>
        <button v-if="event.end_precision === 'manual'" class="ui-button small-button soft" type="button" :disabled="busy" @click="save(true)">恢复自动时间</button>
      </div>
      <p v-if="error" role="alert">{{ error }}</p>
      <p v-if="status" role="status">{{ status }}</p>
    </form>
  </details>
</template>

<style scoped>
.deadline-editor { border-top:1px solid var(--border); margin-top:14px; padding-top:12px; font-size:13px; color:var(--text-body); }
summary { cursor:pointer; font-weight:600; }
form, label { display:grid; gap:8px; min-width:0; }
form { margin-top:8px; }
p { color:var(--text-muted); }
p[role=alert] { color:var(--danger); }
input { width:100%; min-width:0; max-width:100%; box-sizing:border-box; padding:8px; border-radius:8px; border:1px solid var(--border); background:var(--card-bg); color:var(--text); }
.actions { display:flex; flex-wrap:wrap; gap:6px; }
</style>
