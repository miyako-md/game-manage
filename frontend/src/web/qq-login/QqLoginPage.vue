<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { openTicket } from '../../qq-api.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { linkedGameOf } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import Logo from '@/shell/Logo.vue'
import SignInArt from '@/shell/SignInArt.vue'
import TicketForm from './TicketForm.vue'

/**
 * The page of the one-time link the bot sends in the group. It logs in to one game for the QQ that asked,
 * reads nothing of the site and does not sign in to it. The ticket is sent in request bodies only.
 */
const props = defineProps({ ticket: { type: String, default: '' } })
const { go, hideAddress } = useWorkspace()
const stage = ref('loading'), game = ref(''), lasts = ref(0), result = ref(null), problem = ref(''), heading = ref(null)
let disposed = false
const name = computed(() => linkedGameOf(game.value)?.display_name || '')
const TITLES = { unknown: '链接无效', expired: '链接已过期', taken: '链接已在另一个浏览器打开', off: '这个网站没有开启 QQ 登录', failed: '链接没有打开' }
const title = computed(() => stage.value === 'form' ? `登录${name.value}` : stage.value === 'done' ? `已登录${name.value}` : TITLES[stage.value])

/** What a failed request says about the link; '' when another try can still work. */
const verdict = ({ code, status }) => ({ ticket_unknown: 'unknown', ticket_expired: 'expired', ticket_taken: 'taken' })[code] || ({ 400: 'unknown', 422: 'unknown', 404: 'off', 409: 'taken', 410: 'expired' })[status] || ''
function dead(error) { hideAddress(); stage.value = verdict(error) }
function done(answer) { hideAddress(); result.value = answer; stage.value = 'done' }
async function open() {
  if (!props.ticket) { dead({ code: 'ticket_unknown' }); return }
  stage.value = 'loading'
  try {
    const data = await openTicket(props.ticket)
    if (disposed) return
    if (!linkedGameOf(data.game)) throw new Error('网站响应异常，请稍后重试。')
    game.value = data.game
    if (data.done) { done(data.done); return }
    lasts.value = Number(data.expires_in) || 0
    if (lasts.value > 0) stage.value = 'form'; else dead({ code: 'ticket_expired' })
  } catch (error) {
    if (disposed) return
    if (verdict(error)) dead(error); else { problem.value = error.message; stage.value = 'failed' }
  }
}
const root = document.documentElement
watch(game, id => { if (id) root.dataset.page = id })
// What happened is read out, and a phone shows it from its start.
watch(stage, async () => { await nextTick(); heading.value?.focus() })
onMounted(open)
onBeforeUnmount(() => { disposed = true; delete root.dataset.page })
</script>
<template>
  <main class="grid min-h-dvh grid-rows-[auto_1fr] lg:grid-cols-[1fr_30rem] lg:grid-rows-1" :class="game && 'line-' + game">
    <SignInArt :only="game || undefined" />
    <div class="flex flex-col gap-6 px-6 py-8 sm:px-12 lg:justify-center lg:py-12">
      <p class="flex items-center gap-2 font-semibold"><Logo class="size-7" />游戏管家</p>
      <p v-if="stage === 'loading'" role="status" class="flex items-center gap-2.5"><Spinner aria-hidden="true" />正在检查链接</p>
      <h1 v-else id="qq-login-title" ref="heading" tabindex="-1" class="title -mt-2 text-3xl outline-none">{{ title }}</h1>
      <TicketForm v-if="stage === 'form'" :ticket="ticket" :game="game" :lasts="lasts" @done="done" @dead="dead" />
      <template v-else-if="stage === 'done'">
        <dl v-if="result.name" class="panel border-l-4 border-l-(--line) px-4 py-3"><dt class="text-muted-foreground text-sm">角色</dt><dd class="text-xl font-semibold [overflow-wrap:anywhere]">{{ result.name }}</dd></dl>
        <p v-if="result.new">已经给你建好账号，并绑定了这个 QQ。</p>
        <p>回到群里 @ 机器人，发 <b class="font-semibold whitespace-nowrap">我的</b>，就能看到你的资料。</p>
      </template>
      <template v-else-if="stage === 'failed'"><p role="alert">{{ problem }}</p><Button size="lg" @click="open">重试</Button></template>
      <p v-else-if="stage !== 'loading' && stage !== 'off'">{{ stage === 'taken' ? '回到那个浏览器继续。找不到了，就' : '' }}在群里 @ 机器人，重新发 <b class="font-semibold whitespace-nowrap">登录 {{ name || '鸣潮' }}</b><template v-if="!name"> 或 <b class="font-semibold whitespace-nowrap">登录 异环</b></template>，会收到新的链接。</p>
      <Button v-if="!['loading', 'form', 'failed'].includes(stage)" variant="link" class="h-11 self-start px-0" @click="go('#/')">打开游戏管家网站</Button>
    </div>
  </main>
</template>
