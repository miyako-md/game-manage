<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue'
import { loginSite, registerSite } from '../../identity-api.js'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Spinner } from '@/components/ui/spinner'
import Logo from './Logo.vue'

defineProps({ notice: String })
const emit = defineEmits(['done'])
const registering = ref(false), username = ref(''), password = ref(''), invite = ref(''), error = ref(''), busy = ref(false)
const STOPS = { wuthering_waves: [18, 46, 81], nte: [33, 62], endfield: [12, 54, 90] }
let disposed = false
onBeforeUnmount(() => { disposed = true; password.value = invite.value = '' })
function change() { registering.value = !registering.value; error.value = password.value = invite.value = '' }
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
    <div class="board bg-board relative hidden overflow-hidden lg:block" aria-hidden="true">
      <div v-for="(stops, game, index) in STOPS" :key="game" :class="'line-' + game" class="absolute inset-x-0 h-2 bg-(--line)" :style="{ top: 38 + index * 12 + '%' }"><i v-for="stop in stops" :key="stop" class="bg-board-foreground absolute top-1/2 size-7 -translate-1/2 rounded-full border-[6px] border-(--line)" :style="{ left: stop + '%' }" /></div>
      <i class="bg-now absolute inset-y-0 left-[27%] w-1" />
    </div>
    <div class="flex flex-col justify-center gap-6 px-6 py-12 sm:px-12">
      <div><p class="mb-4 flex items-center gap-2 font-semibold lg:hidden"><Logo class="size-6" />游戏管家</p><h1 class="text-2xl font-semibold">{{ registering ? '使用邀请码注册' : '登录游戏管家' }}</h1><p class="text-muted-foreground mt-1">鸣潮、异环、终末地的体力、活动和抽卡，放在一张时刻表里。</p></div>
      <form class="flex flex-col gap-6" @submit.prevent="submit">
        <FieldGroup>
          <Field><FieldLabel for="sign-in-name">用户名</FieldLabel><Input id="sign-in-name" v-model="username" name="username" autocomplete="username" required maxlength="64" class="text-base" :aria-describedby="registering ? 'sign-in-name-hint' : undefined" /><FieldDescription v-if="registering" id="sign-in-name-hint">3–64 位字母、数字、下划线、点或短横线</FieldDescription></Field>
          <Field :data-invalid="!!error || undefined"><FieldLabel for="sign-in-password">密码</FieldLabel><Input id="sign-in-password" v-model="password" name="password" type="password" :autocomplete="registering ? 'new-password' : 'current-password'" required :minlength="registering ? 12 : 1" maxlength="128" class="text-base" :aria-invalid="!!error" :aria-describedby="error ? 'sign-in-error' : registering ? 'sign-in-password-hint' : undefined" /><FieldDescription v-if="registering" id="sign-in-password-hint">至少 12 个字符</FieldDescription></Field>
          <Field v-if="registering"><FieldLabel for="sign-in-invite">邀请码</FieldLabel><Input id="sign-in-invite" v-model="invite" name="invite" autocomplete="off" required maxlength="128" class="text-base" /></Field>
          <FieldError v-if="error || notice" id="sign-in-error">{{ error || notice }}</FieldError>
        </FieldGroup>
        <Button type="submit" size="lg" :disabled="busy"><Spinner v-if="busy" data-icon="inline-start" />{{ busy ? '正在验证' : registering ? '注册并登录' : '登录' }}</Button>
      </form>
      <Button variant="link" type="button" class="self-start px-0" :disabled="busy" @click="change">{{ registering ? '已有账号，去登录' : '使用邀请码注册' }}</Button>
    </div>
  </main>
</template>
