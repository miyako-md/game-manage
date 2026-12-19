<script setup>
import { onBeforeUnmount, ref } from 'vue'

const props = defineProps({ api:{type:Object,required:true} })
const busy = ref(false), loaded = ref(false), enabled = ref(false), hours = ref(24)
const error = ref(''), status = ref(''), messages = ref([]), quiet = ref('')
let disposed = false
onBeforeUnmount(() => { disposed = true })

async function readMessages() {
  const response = await props.api.inbox()
  if (disposed) return
  messages.value = response.messages.filter(item => item.title === '卡池即将截止')
}
async function submit(save = false) {
  if (busy.value) return
  if (save && enabled.value && (!Number.isInteger(hours.value) || hours.value < 1 || hours.value > 168)) {
    error.value = '提前时间请填 1 至 168 的整数。'
    return
  }
  busy.value = true
  error.value = status.value = ''
  try {
    const {rule} = save ? await props.api.save(enabled.value ? hours.value : null) : await props.api.rule()
    if (disposed) return
    enabled.value = rule.draw_deadline_hours != null
    hours.value = rule.draw_deadline_hours ?? 24
    quiet.value = rule.quiet_start ? rule.quiet_start + ' 至 ' + rule.quiet_end : ''
    loaded.value = true
    if (save) status.value = enabled.value ? '已开启截止提醒' : '已关闭截止提醒'
    try { await readMessages() }
    catch { error.value = '收件箱暂时不可用，请稍后刷新。' }
  } catch {
    error.value = save ? '未能确认提醒设置，请刷新核对。' : '无法读取提醒设置，请稍后重试。'
  } finally { busy.value = false }
}
function toggle(event) {
  if (event.target.open && !loaded.value) submit()
}
function localTime(value) {
  return new Date(value).toLocaleString('zh-CN', {hour12:false})
}
</script>
<template>
  <details class="draw-inbox" @toggle="toggle">
    <summary>卡池截止提醒与收件箱</summary>
    <p>仅提醒当前角色已保存的目标，每个目标在截止前提醒一次。消息留在本站，不会发到 QQ 群。</p>
    <form v-if="loaded" @submit.prevent="submit(true)">
      <label><input v-model="enabled" type="checkbox" :disabled="busy">开启站内提醒</label>
      <label>提前 <input v-model.number="hours" type="number" inputmode="numeric" aria-label="提前小时数" min="1" max="168" required :disabled="busy || !enabled"> 小时</label>
      <button class="ui-button small-button primary" type="submit" :disabled="busy">保存提醒</button>
    </form>
    <p v-if="quiet">静默时段为北京时间 {{ quiet }}，静默结束后已过期的目标不补发。</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="status" role="status">{{ status }}</p>
    <div class="inbox-head">
      <b>近期提醒</b>
      <button type="button" class="ui-button small-button" :disabled="busy" @click="submit()">{{ busy ? '处理中…' : '刷新设置与消息' }}</button>
    </div>
    <p v-if="loaded && !error && !messages.length">暂无卡池截止提醒</p>
    <article v-for="message in messages" :key="message.id">
      <time :datetime="message.delivered_at">{{ localTime(message.delivered_at) }}</time>
      <p>{{ message.body }}</p>
    </article>
  </details>
</template>
<style scoped>
.draw-inbox { margin-top:14px; border-top:1px solid var(--border); color:var(--text-body); font-size:14px; overflow-wrap:anywhere }
summary { padding:12px 0 4px; font-weight:600; cursor:pointer; color:var(--text) }
p,time { margin:8px 0; font-size:13px; line-height:1.6 }
form,.inbox-head,label { display:flex; align-items:center; flex-wrap:wrap; gap:8px }
form { gap:12px; margin-block:12px }
.inbox-head { justify-content:space-between }
input[type=number] { width:76px; padding:7px; border-radius:var(--radius-control); border:1px solid var(--border); background:var(--card-bg); color:var(--text); font-size:16px }
input[type=checkbox] { width:17px; height:17px; accent-color:var(--accent) }
article { border-top:1px solid var(--border); margin-top:10px; padding-top:10px }
time { color:var(--text-muted) }
</style>
