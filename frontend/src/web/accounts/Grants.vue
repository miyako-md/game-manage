<script setup>
import { computed, ref } from 'vue'
import { PlusIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { revokeAuthorization, setDefaultRole } from '../../accounts-api.js'
import { endfieldChannelLabel } from '../../endfield-accounts.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import Notice from '@/components/Notice.vue'
import { confirm } from '@/app/confirm.js'
import { gameOf, gameOfAccount, sourceName } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import GameLogin from './GameLogin.vue'

const { state, dashboard, route, replaceQuery } = useWorkspace()
const STATES = { active: '正常', connected: '正常', configured: '正常', expired: '已过期', auth_expired: '已过期', revoked: '已撤销', unconfigured: '未授权', credential_unavailable: '授权凭据不可用', role_unavailable: '角色不在授权范围内' }
const busy = ref(''), error = ref('')
// #/accounts?login=<game> opens the form, so that other pages can link to it.
const wanted = computed(() => route.value.query.get('login') || ''), adding = computed(() => route.value.query.has('login'))
const open = game => replaceQuery({ login: game || 'any' }), close = () => replaceQuery({ login: '' })
const fullName = account => `${gameOf(gameOfAccount(account))?.display_name || ''}${sourceName(account)}`
const isActive = account => account.state === 'active'
async function run(account, action) {
  if (busy.value) return
  busy.value = account.account_id; error.value = ''
  try { await action(); await dashboard.loadAccounts() } catch (failure) { if (failure.name !== 'AbortError') error.value = failure.message } finally { busy.value = '' }
}
const setDefault = (account, role) => isActive(account) && run(account, () => setDefaultRole(account.account_id, role))
async function revoke(account) {
  if (!await confirm({ title: `撤销${fullName(account)}的授权？`, text: '会删除这份授权和它同步的私人数据。游戏账号本身不受影响，之后可以重新授权。', action: '撤销授权' })) return
  run(account, async () => { await revokeAuthorization(account.account_id); toast.success('授权已撤销') })
}
/** Where a Skland grant comes from, when the server says so. */
function origin(account) {
  if (account.provider === 'hypergryph') return endfieldChannelLabel(account.channel)
  if (account.provider !== 'skland') return ''
  if (account.authorization_source === 'manual') return '手动连接'
  if (account.authorization_source !== 'passport') return '来源未提供'
  const parent = state.accounts.find(row => row.account_id === account.parent_account_id && row.provider === 'hypergryph'), role = parent?.roles?.find(row => row.role_id === account.parent_role_id)
  return `来自鹰角授权${role?.display_name ? `“${role.display_name}”` : ''}${parent?.state?.startsWith('revoked') ? '（已撤销）' : ''}`
}
const defaultRole = account => account.roles?.find(role => role.is_default)?.role_id || ''
</script>
<template>
  <Block title="游戏授权">
    <template #actions><Button v-if="!adding" size="sm" @click="open()"><PlusIcon data-icon="inline-start" />添加授权</Button></template>
    <GameLogin v-if="adding" class="mb-5" :wanted="wanted" @done="close" @close="close" />
    <Notice v-if="error" tone="error" class="mb-3">{{ error }}</Notice>
    <p v-if="!state.accounts.length" class="text-muted-foreground border-b py-6">还没有游戏授权。添加后会自动同步体力、角色、抽卡和进度。</p>
    <ul v-else><li v-for="account in state.accounts" :key="account.account_id" class="grid grid-cols-[1.5rem_minmax(0,1fr)] items-center gap-x-3 gap-y-3 border-b py-3 sm:grid-cols-[1.5rem_minmax(0,1.2fr)_minmax(0,1fr)_7rem_auto]">
      <LineBadge :game="gameOfAccount(account)" />
      <p class="min-w-0"><span class="block font-medium">{{ gameOf(gameOfAccount(account))?.display_name }}</span><span class="text-muted-foreground text-[13px]">{{ [sourceName(account), origin(account)].filter(Boolean).join('，') }}</span></p>
      <div class="max-sm:col-start-2"><Select v-if="account.roles?.length > 1" :model-value="defaultRole(account)" :disabled="!!busy || !isActive(account)" @update:model-value="role => setDefault(account, role)"><SelectTrigger class="w-full" :aria-label="`${fullName(account)}的默认角色`"><SelectValue placeholder="选择默认角色" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="(role, index) in account.roles" :key="role.role_id" :value="role.role_id">{{ role.display_name || `角色 ${index + 1}` }}</SelectItem></SelectGroup></SelectContent></Select><p v-else>{{ account.roles?.[0]?.display_name || (account.roles?.length ? '未命名角色' : '没有角色') }}</p></div>
      <p class="max-sm:col-start-2" :class="!isActive(account) && !['connected', 'configured'].includes(account.state) && 'text-destructive font-medium'">{{ STATES[account.state] || '状态未知' }}</p>
      <div class="flex gap-1 max-sm:col-start-2 sm:justify-end"><Button v-if="!isActive(account) && account.provider !== 'skland'" size="sm" :disabled="!!busy" @click="open(gameOfAccount(account))">重新授权</Button><Button size="sm" variant="ghost" :disabled="!!busy || account.state === 'revoked'" @click="revoke(account)">{{ busy === account.account_id ? '正在处理' : '撤销' }}</Button></div>
    </li></ul>
    <p v-if="state.accounts.length" class="text-muted-foreground mt-2 text-[13px]">默认角色用于“今日”和 QQ 查询。游戏页可以随时切换其他角色。</p>
  </Block>
</template>
