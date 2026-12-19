<script setup>
import { onBeforeUnmount, ref } from 'vue'

const props = defineProps({ api:{type:Object,required:true} })
const busy = ref(false), loaded = ref(false), enabled = ref(false), hours = ref(24)
const error = ref(''), status = ref(''), messages = ref([]), quiet = ref('')
const qq = ref(null), qqBusy = ref(false), qqError = ref(''), qqStatus = ref('')
let previousQq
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
    if (save) status.value = enabled.value ? '已开启站内提醒' : '已关闭站内提醒'
    try { await readMessages() }
    catch { error.value = '收件箱暂时不可用，请稍后刷新。' }
  } catch {
    error.value = save ? '未能确认提醒设置，请刷新核对。' : '无法读取提醒设置，请稍后重试。'
  } finally { busy.value = false }
}
async function updateQq(save = false) {
  if (qqBusy.value) return
  qqError.value = qqStatus.value = ''
  const draft = qq.value
  if (save && draft.enabled) {
    if (!draft.bound) return
    if (!Number.isInteger(draft.hours) || draft.hours < 1 || draft.hours > 168) {
      qqError.value = 'QQ 提前时间请填 1 至 168 的整数。'
      return
    }
    if (!draft.quiet_start || !draft.quiet_end) {
      qqError.value = '请填写 QQ 静默起止时间。'
      return
    }
  }
  qqBusy.value = true
  try {
    // Turning off must remain possible even after an incomplete edit.
    const data = save
      ? await props.api.saveQq(draft.enabled ? draft : {...previousQq, enabled:false})
      : await props.api.qqRule()
    if (disposed) return
    previousQq = {...data}
    qq.value = {...data}
    if (save) qqStatus.value = data.enabled ? '已开启 QQ 私聊提醒' : '已关闭 QQ 私聊提醒'
  } catch {
    qqError.value = save ? '无法确认 QQ 提醒设置，请刷新核对绑定和设置。' : '无法读取 QQ 提醒设置，请稍后刷新。'
  } finally { qqBusy.value = false }
}
function refresh() {
  submit()
  updateQq()
}
function toggle(event) {
  if (!event.target.open) return
  if (!loaded.value) submit()
  if (!qq.value) updateQq()
}
function localTime(value) {
  return new Date(value).toLocaleString('zh-CN', {hour12:false})
}
</script>
<template>
  <details class="draw-inbox" @toggle="toggle">
    <summary>卡池截止提醒与收件箱</summary>
    <p>仅提醒当前角色已保存的目标。站内与 QQ 私聊独立设置，每个目标在每个渠道最多提醒一次，不发到群聊。</p>
    <form v-if="loaded" @submit.prevent="submit(true)">
      <label><input v-model="enabled" type="checkbox" :disabled="busy">开启站内提醒</label>
      <label>提前 <input v-model.number="hours" type="number" inputmode="numeric" aria-label="提前小时数" min="1" max="168" required :disabled="busy || !enabled"> 小时</label>
      <button class="ui-button small-button primary" type="submit" :disabled="busy">保存提醒</button>
    </form>
    <p v-if="quiet">静默时段为北京时间 {{ quiet }}，静默结束后已过期的目标不补发。</p>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-if="status" role="status">{{ status }}</p>
    <section class="qq-deadline">
      <b>QQ 私聊提醒</b>
      <p v-if="qq && !qq.bound">没有可用的 QQ 绑定。请前往<a href="#/accounts">账号与授权</a>核对绑定后刷新。</p>
      <form v-if="qq" @submit.prevent="updateQq(true)">
        <label><input v-model="qq.enabled" type="checkbox" :disabled="qqBusy || (!qq.bound && !qq.enabled)">开启 QQ 私聊提醒</label>
        <label>提前 <input v-model.number="qq.hours" type="number" inputmode="numeric" aria-label="QQ 提前小时数" min="1" max="168" required :disabled="qqBusy || !qq.enabled"> 小时</label>
        <label>静默开始 <input v-model="qq.quiet_start" type="time" required :disabled="qqBusy || !qq.enabled"></label>
        <label>静默结束 <input v-model="qq.quiet_end" type="time" required :disabled="qqBusy || !qq.enabled"></label>
        <button class="ui-button small-button primary" type="submit" :disabled="qqBusy || (!qq.bound && !previousQq.enabled)">保存 QQ 提醒</button>
      </form>
      <p v-if="qq?.bound">机器人将私聊已绑定的 QQ，请确保能接收好友消息。静默按北京时间计算，可跨午夜，起止相同表示不静默。静默结束时已截止的目标不补发。</p>
      <p v-if="qqError" role="alert">{{ qqError }}</p>
      <p v-if="qqStatus" role="status">{{ qqStatus }}</p>
    </section>
    <div class="inbox-head">
      <b>近期站内提醒</b>
      <button type="button" class="ui-button small-button" :disabled="busy || qqBusy" @click="refresh">{{ busy || qqBusy ? '处理中…' : '刷新设置与消息' }}</button>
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
.qq-deadline { margin:14px 0; padding-block:12px; border-block:1px solid var(--border) }
input[type=number] { width:76px }
input[type=number],input[type=time] { padding:7px; border-radius:var(--radius-control); border:1px solid var(--border); background:var(--card-bg); color:var(--text); font-size:16px }
input[type=checkbox] { width:17px; height:17px; accent-color:var(--accent) }
article { border-top:1px solid var(--border); margin-top:10px; padding-top:10px }
time { color:var(--text-muted) }
</style>
