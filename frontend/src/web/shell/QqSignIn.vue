<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { CopyIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { clearCsrf } from '../../http-client.js'
import { checkQqSignIn, requestQqSignIn } from '../../identity-api.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { minutes, useCountdown } from '@/app/countdown.js'

/** Signing in by a message in the QQ group: a code to send, and a question every two seconds whether it has arrived. */
const emit = defineEmits(['done', 'cancel'])
const EVERY = 2000
const stage = ref('asking'), code = ref(''), problem = ref(''), again = ref(true), hiccup = ref(false), copyFailed = ref(false), command = ref(null)
const { left, start } = useCountdown()
let attempt = 0, timer = null, checking = null

function stop() { attempt++; clearTimeout(timer); checking?.abort(); checking = null }
const waitText = seconds => seconds > 90 ? `${Math.ceil(seconds / 60)} 分钟` : `${seconds || 60} 秒`
function fail(error) {
  stop(); stage.value = 'failed'; again.value = error.status !== 404
  problem.value = error.status === 404 ? '这个网站没有开启 QQ 登录。' : error.status === 429 ? `操作太频繁，请等 ${waitText(error.retryAfter)}再试。` : error.message
}
async function ask() {
  stop()
  const mine = attempt
  stage.value = 'asking'; code.value = ''; hiccup.value = copyFailed.value = false
  try {
    const data = await requestQqSignIn()
    if (mine !== attempt) return
    code.value = data.code; start(data.expires_in); stage.value = 'waiting'; schedule()
    await nextTick(); command.value?.focus()
  } catch (error) { if (mine === attempt) fail(error) }
}
function schedule(wait = EVERY) { clearTimeout(timer); if (!document.hidden) timer = setTimeout(check, wait) }
async function check() {
  if (stage.value !== 'waiting' || checking || document.hidden) return
  clearTimeout(timer)
  const mine = attempt, request = checking = new AbortController()
  let wait = EVERY
  try {
    const answer = await checkQqSignIn(request.signal)
    if (mine !== attempt) return
    hiccup.value = false
    if (answer.state === 'signed_in') { stop(); stage.value = 'in'; emit('done'); return }
    if (answer.state === 'expired') { stop(); stage.value = 'expired'; return }
    start(answer.expires_in)
  } catch (error) {
    if (mine !== attempt) return
    if (error.status === 404) { fail(error); return }
    // Another tab may have taken the visitor's token; the next question asks for a new one.
    if (error.status === 403) clearCsrf()
    if (error.status === 429) wait = (error.retryAfter || 10) * 1000
    else hiccup.value = true
  }
  checking = null
  if (left.value) schedule(wait); else { stop(); stage.value = 'expired' }
}
// Sending the message covers this page on a phone: it waits, and asks at once when it is seen again.
const seen = () => { if (document.hidden) clearTimeout(timer); else check() }
async function copy() {
  try { await navigator.clipboard.writeText(`登录网站 ${code.value}`); copyFailed.value = false; toast.success('已复制') } catch { copyFailed.value = true }
}
onMounted(() => { document.addEventListener('visibilitychange', seen); ask() })
onBeforeUnmount(() => { document.removeEventListener('visibilitychange', seen); stop() })
</script>
<template>
  <div class="flex flex-col gap-6">
    <p v-if="stage === 'asking'" role="status" class="flex min-h-11 items-center gap-2.5"><Spinner />正在取登录码</p>
    <template v-else-if="stage === 'waiting'">
      <div class="flex flex-col gap-3">
        <p>在群里 @ 机器人，把这句发出去：</p>
        <output ref="command" tabindex="-1" class="panel px-4 py-4 text-center text-2xl font-semibold tracking-wide outline-none select-all sm:text-3xl">登录网站 <span class="whitespace-nowrap tracking-wider">{{ code }}</span></output>
        <Button type="button" size="lg" @click="copy"><CopyIcon data-icon="inline-start" />复制</Button>
        <p v-if="copyFailed" role="alert" class="text-destructive text-sm">没能自动复制，请长按上面这句手动复制。</p>
      </div>
      <div><p role="status" class="flex items-center gap-2.5"><Spinner aria-hidden="true" />{{ hiccup ? '没连上网站，正在重试' : '等你在群里发送' }}</p><p class="text-muted-foreground mt-1 text-sm">{{ minutes(left) }} 内有效。发送后这里会自动登录。</p></div>
    </template>
    <p v-else-if="stage === 'in'" role="status" class="flex min-h-11 items-center gap-2.5"><Spinner />已登录，正在打开</p>
    <template v-else>
      <p role="alert">{{ stage === 'expired' ? '登录码已过期。' : problem }}</p>
      <Button v-if="again || stage === 'expired'" type="button" size="lg" @click="ask">{{ stage === 'expired' ? '换一个登录码' : '重试' }}</Button>
    </template>
    <p v-if="stage !== 'in'" class="text-muted-foreground text-sm">还没有账号的，先在群里发 <b class="text-foreground font-semibold whitespace-nowrap">登录 鸣潮</b> 或 <b class="text-foreground font-semibold whitespace-nowrap">登录 终末地</b>，登录好就有账号。</p>
    <Button v-if="stage !== 'in'" variant="link" type="button" class="h-11 self-start px-0" @click="emit('cancel')">用密码登录</Button>
  </div>
</template>
