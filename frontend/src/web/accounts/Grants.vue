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
import Picture from '@/components/Picture.vue'
import { heroArt } from '@/app/art.js'
import { confirm } from '@/app/confirm.js'
import { GAMES, gameOf, gameOfAccount, sourceName } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import GameLogin from './GameLogin.vue'

const { state, dashboard, route, replaceQuery } = useWorkspace()
const STATES = { active: '正常', connected: '正常', configured: '正常', expired: '已过期', auth_expired: '已过期', revoked: '已撤销', unconfigured: '未授权', credential_unavailable: '授权凭据不可用', role_unavailable: '角色不在授权范围内' }
const busy = ref(''), error = ref('')
// #/accounts?login=<game> opens the form, so that other pages can link to it.
const wanted = computed(() => route.value.query.get('login') || ''), adding = computed(() => route.value.query.has('login'))
const open = game => replaceQuery({ login: game || 'any' }), close = () => replaceQuery({ login: '' })
const fullName = account => `${gameOf(gameOfAccount(account))?.display_name || ''}${sourceName(account)}`
const games = computed(() => GAMES.map(game => ({ ...game, accounts: state.accounts.filter(account => gameOfAccount(account) === game.game_id) })))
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
  <Block title="游戏授权" plain>
    <template #actions><Button v-if="!adding" size="sm" @click="open()"><PlusIcon data-icon="inline-start" />添加授权</Button></template>
    <GameLogin v-if="adding" class="panel mb-5 px-5 py-4" :wanted="wanted" @done="close" @close="close" />
    <Notice v-if="error" tone="error" class="mb-3">{{ error }}</Notice>
    <p v-if="!state.accounts.length" class="text-muted-foreground mb-4">还没有游戏授权。添加后会自动同步体力、角色、抽卡和进度。</p>
    <div class="grid gap-4 lg:grid-cols-3">
      <section v-for="game in games" :key="game.game_id" class="panel overflow-hidden" :class="'line-' + game.game_id" :aria-label="game.display_name">
        <div class="on-art relative h-28 bg-[#0b0e12]"><Picture :candidates="[heroArt(game.game_id)]" class="absolute inset-0 size-full object-cover object-[50%_30%]" /><i class="absolute inset-0 bg-linear-to-t from-black/75 to-transparent" /><h3 class="title absolute inset-x-4 bottom-3 flex items-center gap-3 text-xl"><LineBadge :game="game.game_id" size="lg" />{{ game.display_name }}</h3></div>
        <p v-if="!game.accounts.length" class="flex items-center justify-between gap-3 px-4 py-4"><span class="text-muted-foreground">还没有授权</span><Button size="sm" variant="outline" @click="open(game.game_id)">连接{{ game.display_name }}</Button></p>
        <ul v-else class="px-4"><li v-for="account in game.accounts" :key="account.account_id" class="flex flex-col gap-2.5 border-b py-3.5 last:border-b-0">
          <div class="flex items-start justify-between gap-3"><p class="min-w-0"><span class="block font-medium">{{ sourceName(account) }}</span><span v-if="origin(account)" class="text-muted-foreground text-[13px]">{{ origin(account) }}</span></p><p class="shrink-0" :class="!isActive(account) && !['connected', 'configured'].includes(account.state) ? 'text-destructive font-medium' : 'text-ok'">{{ STATES[account.state] || '状态未知' }}</p></div>
          <div><Select v-if="account.roles?.length > 1" :model-value="defaultRole(account)" :disabled="!!busy || !isActive(account)" @update:model-value="role => setDefault(account, role)"><SelectTrigger class="w-full" :aria-label="`${fullName(account)}的默认角色`"><SelectValue placeholder="选择默认角色" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="(role, index) in account.roles" :key="role.role_id" :value="role.role_id">{{ role.display_name || `角色 ${index + 1}` }}</SelectItem></SelectGroup></SelectContent></Select><p v-else>{{ account.roles?.[0]?.display_name || (account.roles?.length ? '未命名角色' : '没有角色') }}</p></div>
          <div class="-ml-2.5 flex gap-1"><Button v-if="!isActive(account) && account.provider !== 'skland'" size="sm" class="ml-2.5" :disabled="!!busy" @click="open(gameOfAccount(account))">重新授权</Button><Button size="sm" variant="ghost" :disabled="!!busy || account.state === 'revoked'" @click="revoke(account)">{{ busy === account.account_id ? '正在处理' : '撤销' }}</Button></div>
        </li></ul>
      </section>
    </div>
    <p v-if="state.accounts.length" class="text-muted-foreground mt-2 text-[13px]">默认角色用于“今日”和 QQ 查询。游戏页可以随时切换其他角色。</p>
  </Block>
</template>
