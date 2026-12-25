<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { loginSite, registerSite } from '../../identity-api.js'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Spinner } from '@/components/ui/spinner'
import Logo from './Logo.vue'
import QqSignIn from './QqSignIn.vue'
import SignInArt from './SignInArt.vue'

const props = defineProps({ notice: String })
const emit = defineEmits(['done'])
const registering = ref(false), username = ref(''), password = ref(''), invite = ref(''), error = ref(''), busy = ref(false)
const viaQq = ref(false), heading = ref(null)
let disposed = false
onBeforeUnmount(() => { disposed = true; password.value = invite.value = '' })
function change() { registering.value = !registering.value; error.value = password.value = invite.value = '' }
async function useQq(on) { viaQq.value = on; error.value = password.value = invite.value = ''; await nextTick(); (on ? heading.value : document.getElementById('sign-in-qq'))?.focus() }
// Signed in, but the site could not be read: the reason stands below the password.
watch(() => props.notice, text => { if (text) viaQq.value = false })
async function submit() {
  if (busy.value) return
  busy.value = true; error.value = ''
  const body = { username: username.value.trim(), password: password.value, invite: invite.value.trim() }
  try {
    await (registering.value ? registerSite(body) : loginSite(body))
    if (!disposed) emit('done')
  } catch (failure) {
    if (!disposed && failure.name !== 'AbortError') error.value = failure.status === 401 ? '用户名或密码不正确' : failure.message
  } finally {
    password.value = invite.value = ''
    if (!disposed) { busy.value = false; if (error.value) { await nextTick(); document.getElementById('sign-in-password')?.focus() } }
  }
}
</script>
<template>
  <main class="grid min-h-dvh lg:grid-cols-[1fr_30rem]">
    <SignInArt />
    <div class="flex flex-col gap-6 px-6 py-10 sm:px-12 lg:justify-center lg:py-12">
      <div><p class="mb-4 flex items-center gap-2 font-semibold"><Logo class="size-7" />游戏管家</p><h1 ref="heading" tabindex="-1" class="title text-3xl outline-none">{{ viaQq ? '用 QQ 登录' : registering ? '使用邀请码注册' : '登录游戏管家' }}</h1><p class="text-muted-foreground mt-1">鸣潮、异环和终末地的体力、活动和角色，都在这里。</p></div>
      <QqSignIn v-if="viaQq" @done="emit('done')" @cancel="useQq(false)" />
      <template v-else>
      <form class="flex flex-col gap-6 [&_input]:h-11" @submit.prevent="submit">
        <FieldGroup>
          <Field><FieldLabel for="sign-in-name">用户名</FieldLabel><Input id="sign-in-name" v-model="username" name="username" autocomplete="username" required maxlength="64" class="text-base" :aria-describedby="registering ? 'sign-in-name-hint' : undefined" /><FieldDescription v-if="registering" id="sign-in-name-hint">3–64 位字母、数字、下划线、点或短横线</FieldDescription></Field>
          <Field :data-invalid="!!error || undefined"><FieldLabel for="sign-in-password">密码</FieldLabel><Input id="sign-in-password" v-model="password" name="password" type="password" :autocomplete="registering ? 'new-password' : 'current-password'" required :minlength="registering ? 12 : 1" maxlength="128" class="text-base" :aria-invalid="!!error" :aria-describedby="error ? 'sign-in-error' : registering ? 'sign-in-password-hint' : undefined" /><FieldDescription v-if="registering" id="sign-in-password-hint">至少 12 个字符</FieldDescription></Field>
          <Field v-if="registering"><FieldLabel for="sign-in-invite">邀请码</FieldLabel><Input id="sign-in-invite" v-model="invite" name="invite" autocomplete="off" required maxlength="128" class="text-base" /></Field>
          <FieldError v-if="error || notice" id="sign-in-error">{{ error || notice }}</FieldError>
        </FieldGroup>
        <Button type="submit" size="lg" :disabled="busy"><Spinner v-if="busy" data-icon="inline-start" />{{ busy ? '正在验证' : registering ? '注册并登录' : '登录' }}</Button>
      </form>
      <template v-if="!registering">
        <p class="text-muted-foreground flex items-center gap-3 text-sm before:h-px before:flex-1 before:bg-border after:h-px after:flex-1 after:bg-border">或</p>
        <Button id="sign-in-qq" type="button" variant="outline" size="lg" :disabled="busy" @click="useQq(true)">用 QQ 登录</Button>
      </template>
      <Button variant="link" type="button" class="h-11 self-start px-0" :disabled="busy" @click="change">{{ registering ? '已有账号，去登录' : '使用邀请码注册' }}</Button>
      </template>
    </div>
  </main>
</template>
