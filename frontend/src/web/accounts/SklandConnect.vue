<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import { connectCloudSkland, connectCloudSklandPassport } from '../../accounts-api.js'
import { endfieldChannelLabel } from '../../endfield-accounts.js'
import { subscribeSessionInvalidation } from '../../http-client.js'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import Notice from '@/components/Notice.vue'
import { useWorkspace } from '@/app/workspace.js'

/** Connects the Skland profile of an Endfield role, through a Hypergryph grant or by hand. */
const { state, user, route, dashboard } = useWorkspace()
const accountId = ref(''), roleId = ref(''), cred = ref(''), device = ref(''), busy = ref(''), error = ref('')
// Only this user's own active grants, and only roles the server listed.
const sources = computed(() => state.accounts.filter(account => account.provider === 'hypergryph' && account.game === 'endfield' && account.state === 'active' && (!account.user_id || String(account.user_id) === user.value)))
const source = computed(() => sources.value.find(account => account.account_id === accountId.value)), roles = computed(() => source.value?.roles || []), role = computed(() => roles.value.find(row => row.role_id === roleId.value))
const connected = computed(() => state.accounts.some(account => account.provider === 'skland' && account.state === 'active' && account.parent_account_id === accountId.value && account.parent_role_id === roleId.value))
const stamp = computed(() => JSON.stringify([user.value, source.value?.account_id, source.value?.grant_id, source.value?.version, source.value?.state, roles.value, roleId.value]))
watch(sources, rows => { if (!rows.some(row => row.account_id === accountId.value)) accountId.value = rows.length === 1 ? rows[0].account_id : '' }, { immediate: true })
watch(roles, rows => { if (!rows.some(row => row.role_id === roleId.value)) roleId.value = rows.length === 1 ? rows[0].role_id : '' }, { immediate: true })
let operation = 0, controller = null
function clear() { operation++; controller?.abort(); controller = null; busy.value = error.value = cred.value = device.value = '' }
watch(stamp, clear, { flush: 'sync' })
async function run(kind, request) {
  if (busy.value) return
  const mine = ++operation, started = stamp.value, current = () => mine === operation && started === stamp.value
  controller = new AbortController(); busy.value = kind; error.value = ''
  try {
    await request(controller.signal)
    if (!current()) return
    toast.success('森空岛档案已连接', { description: '理智、干员和基建会在后台同步。' }); dashboard.loadAccounts()
  } catch (failure) {
    if (!current() || failure.name === 'AbortError') return
    error.value = failure.status === 409 && failure.code === 'skland_role_mismatch' ? '选中的鹰角角色和森空岛的角色对不上，请核对后重试，或使用手动连接。'
      : failure.status === 409 && failure.code === 'authorization_changed' ? '来源授权已经变化，请更新显示后重新选择。原有授权没有改动。'
      : `${failure.name === 'HttpError' ? failure.message : '连接失败，请稍后重试'}。原有授权没有改动，也可以使用手动连接。`
  } finally { if (current()) { busy.value = ''; controller = null } }
}
const connect = () => role.value && run('passport', signal => connectCloudSklandPassport(accountId.value, roleId.value, { signal }))
function connectByHand() {
  const secret = cred.value.trim(), id = device.value.trim()
  if (busy.value || !secret) return
  cred.value = device.value = ''
  run('manual', signal => connectCloudSkland(secret, id, { signal }))
}
const stop = subscribeSessionInvalidation(clear), panel = ref(null)
// Other pages link here with ?focus=skland.
onMounted(() => { if (route.value.query.get('focus') === 'skland') panel.value?.scrollIntoView({ block: 'start' }) })
onBeforeUnmount(() => { stop(); clear() })
</script>
<template>
  <div ref="panel" class="scroll-mt-20"><Block title="连接森空岛" note="终末地">
    <p class="text-muted-foreground max-w-prose">理智、干员、基建和挑战来自森空岛档案，抽卡来自鹰角授权。两者属于同一个角色时会合并显示。</p>
    <Notice v-if="error" tone="error" class="mt-3">{{ error }}</Notice>
    <form v-if="sources.length" class="mt-4" @submit.prevent="connect"><FieldGroup>
      <Field v-if="sources.length > 1"><FieldLabel for="skland-account">用哪个鹰角授权</FieldLabel><Select v-model="accountId" :disabled="!!busy"><SelectTrigger id="skland-account" class="w-full"><SelectValue placeholder="请选择" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="account in sources" :key="account.account_id" :value="account.account_id">{{ account.roles?.find(row => row.is_default)?.display_name || account.roles?.[0]?.display_name || '未命名角色' }}（{{ endfieldChannelLabel(account.channel) }}）</SelectItem></SelectGroup></SelectContent></Select></Field>
      <Field v-if="roles.length > 1"><FieldLabel for="skland-role">哪个角色</FieldLabel><Select v-model="roleId" :disabled="!!busy || !source"><SelectTrigger id="skland-role" class="w-full"><SelectValue placeholder="请选择" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="(row, index) in roles" :key="row.role_id" :value="row.role_id">{{ row.display_name || `角色 ${index + 1}` }}{{ row.is_default ? '（默认）' : '' }}</SelectItem></SelectGroup></SelectContent></Select></Field>
      <p v-if="source && !roles.length">这个鹰角授权里没有可用的角色，请重新授权，或使用手动连接。</p>
      <p v-if="connected">“{{ role.display_name || '未命名角色' }}”已经连接。读取异常时可以重新连接。</p>
      <Button type="submit" class="self-start" :variant="connected ? 'outline' : 'default'" :disabled="!!busy || !role">{{ busy === 'passport' ? '正在连接' : connected ? '重新连接' : role ? `连接“${role.display_name || '未命名角色'}”的森空岛` : '连接森空岛' }}</Button>
    </FieldGroup></form>
    <p v-else class="mt-3">还没有可用的鹰角授权。先在上面添加终末地授权，或使用手动连接。</p>
    <details class="mt-4"><summary class="cursor-pointer font-medium">手动连接</summary><form class="mt-3" @submit.prevent="connectByHand"><FieldGroup>
      <Field><FieldLabel for="skland-cred">森空岛 cred</FieldLabel><Input id="skland-cred" v-model="cred" type="password" autocomplete="off" maxlength="4096" :disabled="!!busy" /><FieldDescription>等同于森空岛的登录凭证，请只在自己的设备上获取。提交后会从页面清除。</FieldDescription></Field>
      <Field><FieldLabel for="skland-device">设备标识（可选）</FieldLabel><Input id="skland-device" v-model="device" autocomplete="off" maxlength="512" :disabled="!!busy" /></Field>
      <Button type="submit" variant="outline" class="self-start" :disabled="!!busy || !cred.trim()">{{ busy === 'manual' ? '正在连接' : '手动连接' }}</Button>
    </FieldGroup></form></details>
  </Block></div>
</template>
