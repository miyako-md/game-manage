<script setup>
import { ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import { revokeAuthorization, setDefaultRole } from '../../accounts-api.js'
import { Button } from '@/components/ui/button'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import LineBadge from '@/components/LineBadge.vue'
import Notice from '@/components/Notice.vue'
import { confirm } from '@/app/confirm.js'
import { sourceName } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import { GIVES, STATES, originOf, works } from './model.js'

/** The grants of one game (model.js); null closes the sheet. Logging in happens on the page, where a security check can be drawn. */
const props = defineProps({ card: { type: Object, default: null } })
const emit = defineEmits(['close', 'login', 'skland', 'emptied'])
const { state, dashboard } = useWorkspace()
const shown = ref(null), busy = ref(''), error = ref('')
let leaving = false
watch(() => props.card, (card, before) => { if (card) shown.value = card; if (card && !before) { error.value = ''; leaving = false } }, { immediate: true })
const fullName = account => shown.value.title + sourceName(account)
async function run(account, action) {
  if (busy.value) return
  busy.value = account.account_id; error.value = ''
  try { await action(); await dashboard.loadAccounts() } catch (failure) { if (failure.name !== 'AbortError') error.value = failure.message } finally { busy.value = '' }
}
const setDefault = (account, role) => account.state === 'active' && run(account, () => setDefaultRole(account.account_id, role))
async function revoke(account) {
  if (!await confirm({ title: `撤销${fullName(account)}的授权？`, text: '会删除这份授权和它同步的私人数据。游戏账号本身不受影响，之后可以重新授权。', action: '撤销授权' })) return
  await run(account, async () => { await revokeAuthorization(account.account_id); toast.success('授权已撤销') })
  if (!props.card?.accounts.length) emit('close')
}
/** The page takes the focus over, so the closing sheet must not give it back to its button. */
function leave(event, ...values) { leaving = true; emit('close'); emit(event, ...values) }
// With its last grant a card loses the button that opened this sheet.
function returnFocus(event) { if (leaving) event.preventDefault(); else if (!shown.value.accounts.length) { event.preventDefault(); emit('emptied', shown.value.game) } }
const defaultRole = account => account.roles?.find(role => role.is_default)?.role_id || ''
// The card also knows of a grant the game refuses while the site still lists it as good.
const sound = account => works(account) && shown.value.sources.find(source => source.provider === account.provider)?.state !== 'broken'
const missing = card => card.game === 'endfield' && card.sources.find(source => source.provider === 'skland' && source.state === 'missing')
</script>
<template>
  <Sheet :open="!!card" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md" @close-auto-focus="returnFocus">
      <template v-if="shown">
        <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="title flex items-center gap-2.5 text-xl"><LineBadge :game="shown.game" />{{ shown.title }}的登录</SheetTitle><SheetDescription>默认角色用于“今日”和 QQ 查询，游戏页可以随时切换其他角色。</SheetDescription></SheetHeader>
        <div class="flex flex-1 flex-col gap-3 overflow-y-auto overscroll-contain px-5 py-5 text-[15px]" :class="'line-' + shown.game">
          <Notice v-if="error" tone="error">{{ error }}</Notice>
          <section v-for="account in shown.accounts" :key="account.account_id" class="bg-card rounded-xl border p-4" :aria-label="sourceName(account)">
            <div class="flex items-start justify-between gap-3"><h3 class="font-semibold">{{ sourceName(account) }}</h3><p class="shrink-0 text-[13px] font-medium" :class="sound(account) ? 'text-ok' : 'text-destructive'">{{ works(account) && !sound(account) ? '已过期' : STATES[account.state] || '状态未知' }}</p></div>
            <p v-if="originOf(account, state.accounts) || GIVES[account.provider]" class="text-muted-foreground mt-0.5 text-[13px]">{{ [originOf(account, state.accounts), GIVES[account.provider] && `提供${GIVES[account.provider]}`].filter(Boolean).join('，') }}</p>
            <div class="mt-3"><template v-if="account.roles?.length > 1"><p class="mb-1.5 text-[13px] font-medium">默认角色</p><Select :model-value="defaultRole(account)" :disabled="!!busy || account.state !== 'active'" @update:model-value="role => setDefault(account, role)"><SelectTrigger class="w-full" :aria-label="`${fullName(account)}的默认角色`"><SelectValue placeholder="选择默认角色" /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="(role, index) in account.roles" :key="role.role_id" :value="role.role_id">{{ role.display_name || `角色 ${index + 1}` }}</SelectItem></SelectGroup></SelectContent></Select></template><p v-else>{{ account.roles?.[0]?.display_name || (account.roles?.length ? '未命名角色' : '没有角色') }}</p></div>
            <div class="mt-3.5 flex flex-wrap items-center justify-between gap-2"><Button size="sm" :variant="sound(account) ? 'outline' : 'default'" :disabled="!!busy" @click="account.provider === 'skland' ? leave('skland') : leave('login', shown.game)">{{ account.provider === 'skland' ? '重新连接' : '重新授权' }}</Button><Button size="sm" variant="ghost" class="text-destructive hover:text-destructive" :disabled="!!busy || account.state === 'revoked'" :aria-label="`撤销${fullName(account)}的授权`" @click="revoke(account)">{{ busy === account.account_id ? '正在处理' : '撤销授权' }}</Button></div>
          </section>
          <section v-if="missing(shown)" class="rounded-xl border border-dashed p-4" aria-label="森空岛档案"><div class="flex items-start justify-between gap-3"><h3 class="font-semibold">森空岛档案</h3><p class="text-muted-foreground shrink-0 text-[13px]">还没连接</p></div><p class="text-muted-foreground mt-0.5 text-[13px]">提供理智、干员、基建和挑战。</p><Button size="sm" class="mt-3.5" @click="leave('skland')">连接森空岛</Button></section>
          <p v-if="shown.game === 'endfield'" class="text-muted-foreground text-[13px]">两份授权属于同一个角色时，会合并成一个显示。</p>
          <Button variant="outline" class="mt-1 self-start" :disabled="!!busy" @click="leave('login', shown.game)">添加另一个{{ shown.title }}账号</Button>
        </div>
      </template>
    </SheetContent>
  </Sheet>
</template>
