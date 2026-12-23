<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue'
import { loginSite, registerSite } from '../../identity-api.js'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Spinner } from '@/components/ui/spinner'
import { signInArt } from '@/app/art.js'
import { GAMES } from '@/app/games.js'
import Picture from '@/components/Picture.vue'
import Logo from './Logo.vue'

defineProps({ notice: String })
const emit = defineEmits(['done'])
const registering = ref(false), username = ref(''), password = ref(''), invite = ref(''), error = ref(''), busy = ref(false)
// The part of each wide picture that its narrow column shows.
const POSITIONS = { wuthering_waves: 'object-[64%_40%]', nte: 'object-[50%_20%]', endfield: 'object-[26%_20%]' }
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
    <div class="relative grid h-44 grid-cols-3 overflow-hidden bg-[#0b0e12] lg:h-auto" aria-hidden="true">
      <div v-for="game in GAMES" :key="game.game_id" class="relative overflow-hidden border-b-4 border-(--line)" :class="'line-' + game.game_id"><Picture :candidates="[signInArt[game.game_id]]" class="absolute inset-0 size-full object-cover" :class="POSITIONS[game.game_id]" eager /></div>
      <div class="absolute inset-0 bg-linear-to-t from-[#0b0e12]/70 to-transparent to-50%" />
    </div>
    <div class="flex flex-col gap-6 px-6 py-10 sm:px-12 lg:justify-center lg:py-12">
      <div><p class="mb-4 flex items-center gap-2 font-semibold"><Logo class="size-7" />游戏管家</p><h1 class="title text-3xl">{{ registering ? '使用邀请码注册' : '登录游戏管家' }}</h1><p class="text-muted-foreground mt-1">鸣潮、异环和终末地的体力、活动和角色，都在这里。</p></div>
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
