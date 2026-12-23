<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { cancelCloudBilibiliQr, commitCloudBilibiliQr, getCloudBilibiliSession, getCloudBilibiliStatus, pollCloudBilibiliQr, startCloudBilibiliCookie, startCloudBilibiliQr, submitCloudBilibiliSessdata } from '../../../cloud-bilibili-api.js'
import { subscribeSessionInvalidation } from '../../../http-client.js'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import SettingRow from '../SettingRow.vue'
import MoreButton from './MoreButton.vue'

/** The Bilibili login the site reads public notices with. The secret leaves the page before the request starts. */
const LABELS = { waiting_scan: '请用哔哩哔哩 App 扫码', waiting_confirm: '请在哔哩哔哩 App 里确认', verifying: '正在验证授权', pending_save: '账号已验证，等待保存', expired: '这次授权已过期，请重新开始', blocked: '这次授权已停止', cancelled: '已取消' }
const STOPPING = ['UPSTREAM_RESTRICTED', 'SECURITY_VERIFICATION_REQUIRED', 'UNSUPPORTED_RESPONSE']
const account = ref(null), reading = ref(false), session = ref(null), state = ref('ready'), mode = ref('cookie'), secret = ref(''), busy = ref(false), error = ref(''), message = ref('')
let generation = 0, stopped = false, timer, deadline = 0, controller = new AbortController()
const cancel = id => { if (id) cancelCloudBilibiliQr(id).catch(() => {}) }
function clear() {
  generation++; controller.abort(); controller = new AbortController(); clearTimeout(timer)
  cancel(session.value?.session_id); session.value = null; busy.value = reading.value = false; secret.value = ''
}
const stop = subscribeSessionInvalidation(() => { clear(); account.value = null; state.value = 'ready'; message.value = error.value = '' })
function update(result) {
  state.value = result.state || state.value
  if (state.value !== 'complete') return
  account.value = result.account; clear(); state.value = 'complete'; message.value = result.warning || 'B 站授权已加密保存。'
}
function failed(failure, fallback) {
  error.value = failure.message || fallback; state.value = failure.state || 'failed'
  if (failure.status === 410) { clear(); state.value = 'expired' }
  if (STOPPING.includes(failure.errorCode)) { clear(); state.value = 'blocked' }
}
async function run(action, fallback = 'B 站授权暂时不可用，请稍后重试') {
  if (stopped || busy.value) return
  const mine = generation, current = () => !stopped && mine === generation
  busy.value = true; error.value = ''
  try { const result = await action(controller.signal, current); if (current() && result) update(result) }
  catch (failure) { if (current() && failure.name !== 'AbortError') failed(failure, fallback) } finally { if (mine === generation) busy.value = false }
}
function schedule() {
  clearTimeout(timer)
  if (stopped || mode.value !== 'qr' || !session.value || !['waiting_scan', 'waiting_confirm'].includes(state.value)) return
  timer = setTimeout(async () => {
    if (Date.now() >= deadline) { clear(); state.value = 'expired'; return }
    const id = session.value?.session_id
    if (id) { await run(signal => pollCloudBilibiliQr(id, signal)); schedule() }
  }, 3000)
}
async function scan() {
  if (busy.value) return
  clear(); mode.value = 'qr'; message.value = ''; state.value = 'ready'
  await run(async (signal, current) => {
    const result = await startCloudBilibiliQr(signal)
    if (!current()) { cancel(result.session_id); return null }
    session.value = result; deadline = Date.now() + (result.qr_expires_in || 0) * 1000
    return result
  }, '无法开始 B 站授权')
  schedule()
}
async function submit() {
  let value = secret.value.trim()
  if (busy.value || !value) return
  clear(); mode.value = 'cookie'; message.value = ''; state.value = 'verifying'
  await run(async (signal, current) => {
    const created = await startCloudBilibiliCookie(signal)
    if (!current()) { cancel(created.session_id); return null }
    session.value = created
    const pending = submitCloudBilibiliSessdata(created.session_id, value, signal)
    value = ''
    return pending
  }, 'B 站授权验证失败，原授权已保留')
}
const withSession = action => { const id = session.value?.session_id; return id ? run(signal => action(id, signal)) : undefined }
const check = async () => { await withSession(getCloudBilibiliSession); schedule() }
function useCookie() { clear(); mode.value = 'cookie'; state.value = 'ready'; error.value = message.value = '' }
function giveUp() { clear(); state.value = 'cancelled'; message.value = error.value = '' }
async function load() {
  const mine = generation
  reading.value = true
  try { const value = await getCloudBilibiliStatus(controller.signal); if (!stopped && mine === generation) account.value = value }
  catch (failure) { if (!stopped && mine === generation && failure.name !== 'AbortError') { account.value = null; error.value ||= failure.message } } finally { if (mine === generation) reading.value = false }
}
const open = ref(false), told = computed(() => message.value || LABELS[state.value])
const summary = computed(() => account.value?.configured ? `当前账号：${account.value.nickname || account.value.uid || '已配置'}，${account.value.state === 'validated' ? '已验证' : '已配置'}` : account.value?.state === 'storage_error' ? '读取授权失败，无法确认是否已配置。请检查服务端的密钥和存储。' : account.value ? '还没有配置。' : reading.value ? '正在读取授权状态' : '还没有确认授权状态，请刷新。')
onMounted(load); onBeforeUnmount(() => { stopped = true; stop(); clear() })
</script>
<template>
  <SettingRow name="B 站公共来源授权" :note="summary" :warn="account?.state === 'storage_error'">
    <Button size="sm" variant="outline" :disabled="busy || reading" @click="load">刷新状态</Button><MoreButton v-model="open" label="更换授权" of="B 站公共来源授权" />
    <template v-if="open || error || told" #more>
      <p v-if="error" role="alert" class="text-destructive pb-2">{{ error }}</p><p v-if="told" role="status" class="pb-2">{{ told }}</p>
      <template v-if="open">
        <form v-if="mode === 'cookie'" class="max-w-xl" @submit.prevent="submit"><Field><FieldLabel for="bili-sessdata">SESSDATA</FieldLabel><div class="flex gap-2"><Input id="bili-sessdata" v-model="secret" type="password" autocomplete="off" maxlength="4096" :disabled="busy" /><Button type="submit" class="shrink-0" :disabled="busy || !secret.trim()">验证并保存</Button></div><FieldDescription>不需要完整的 Cookie。验证后在云端加密保存。</FieldDescription></Field></form>
        <img v-if="session?.qr_image?.startsWith('data:image/png;base64,') && ['waiting_scan', 'waiting_confirm'].includes(state)" :src="session.qr_image" alt="B 站登录二维码" width="200" height="200" class="rounded-md bg-white p-2" />
        <div class="mt-3 flex flex-wrap gap-2"><Button size="sm" variant="outline" :disabled="busy" @click="scan">{{ session && mode === 'qr' ? '重新生成二维码' : '改用扫码' }}</Button><Button v-if="mode === 'qr'" size="sm" variant="outline" @click="useCookie">改用 SESSDATA</Button><Button v-if="state === 'pending_save'" size="sm" :disabled="busy" @click="withSession(commitCloudBilibiliQr)">重试保存</Button><Button v-if="session && ['failed', 'verifying', 'ready'].includes(state)" size="sm" variant="outline" :disabled="busy" @click="check">检查结果</Button><Button v-if="session" size="sm" variant="ghost" @click="giveUp">取消</Button></div>
      </template>
    </template>
  </SettingRow>
</template>
