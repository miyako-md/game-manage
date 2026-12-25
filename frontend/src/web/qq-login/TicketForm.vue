<script setup>
import { computed, watch } from 'vue'
import { ticketLogin } from '../../qq-api.js'
import { FieldGroup } from '@/components/ui/field'
import LoginFields from '@/accounts/LoginFields.vue'
import { useGameLogin } from '@/accounts/login.js'
import { gameOf } from '@/app/games.js'
import { minutes, useCountdown } from '@/app/countdown.js'
import Notice from '@/components/Notice.vue'

const props = defineProps({ ticket: { type: String, required: true }, game: { type: String, required: true }, lasts: Number })
/** done: { name, new }. dead: the error of a link that cannot be used any more. */
const emit = defineEmits(['done', 'dead'])
const SOURCES = { wuthering_waves: '库街区', nte: '塔吉多' }
const name = computed(() => gameOf(props.game).display_name)
const { left, start } = useCountdown()
start(props.lasts)
// The link itself can end during any of the three steps; the login only knows about its own session.
const guarded = Object.fromEntries(Object.entries(ticketLogin(props.ticket)).map(([step, request]) => [step, async (...given) => {
  try { return await request(...given) } catch (error) { if (error.code?.startsWith('ticket_')) emit('dead', error); throw error }
}]))
const login = useGameLogin({ api: guarded, onDone: (_chosen, answer) => emit('done', answer) })
login.choose(props.game)
const { active, busy, submit } = login
// A login that has begun runs on its own time.
watch(() => !left.value && !active.value && !busy.value, over => { if (over) emit('dead', { code: 'ticket_expired' }) })
</script>
<template>
  <form class="flex flex-col gap-6" aria-labelledby="qq-login-title" @submit.prevent="submit">
    <Notice tone="warning" title="这是群里发给你本人的链接"><span class="text-foreground">不是你自己要的，不要填手机号，否则你的资料会登录到别人名下。</span></Notice>
    <FieldGroup class="[&_button]:min-h-11 [&_button[type=submit]]:flex-1 [&_input]:h-11"><LoginFields :login="login" /></FieldGroup>
    <p class="text-muted-foreground text-sm">用{{ SOURCES[game] }}绑定的手机号。手机号和验证码只用于这次登录，不会保存。<template v-if="!active">链接 {{ minutes(left) }} 内有效，只能登录{{ name }}。</template></p>
  </form>
</template>
