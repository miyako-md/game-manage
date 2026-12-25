<script setup>
import { nextTick, watch } from 'vue'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldError, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Spinner } from '@/components/ui/spinner'
import { minutes } from '@/app/countdown.js'

/** Phone, security check, message and code of one login (login.js), for a FieldGroup inside a form. The slot stands beside the main button. */
const props = defineProps({ login: { type: Object, required: true } })
const { holder, mobile, code, session, busy, error, notice, captchaState, needsCaptcha, validMobile, remaining, cooldown, active, canStart, canSend, canLogin, send } = props.login
watch(notice, async text => { if (text) { await nextTick(); document.getElementById('login-code')?.focus() } })
const only = (value, length) => value.replace(/\D/g, '').slice(0, length)
</script>
<template>
  <Field :data-invalid="(!!mobile && mobile.length === 11 && !validMobile) || undefined"><FieldLabel for="login-mobile">手机号</FieldLabel><Input id="login-mobile" :model-value="mobile" type="tel" inputmode="numeric" autocomplete="tel-national" class="text-base" :readonly="!!busy" aria-describedby="login-mobile-hint" @update:model-value="value => mobile = only(value, 11)" /><FieldDescription id="login-mobile-hint">{{ mobile.length === 11 && !validMobile ? '请检查号码，需要中国大陆的手机号。' : '11 位中国大陆手机号' }}</FieldDescription></Field>
  <template v-if="active">
    <Field v-if="needsCaptcha"><FieldLabel>安全验证</FieldLabel><FieldDescription role="status">{{ { loading: '正在加载安全验证', ready: '请完成下面的安全验证', passed: '验证通过，可以发送短信' }[captchaState] }}</FieldDescription></Field>
    <Field><FieldLabel for="login-code">短信验证码</FieldLabel><div class="flex gap-2"><Input id="login-code" :model-value="code" inputmode="numeric" autocomplete="one-time-code" class="text-base tracking-widest" :readonly="!!busy" @update:model-value="value => code = only(value, 8)" /><Button type="button" variant="outline" class="shrink-0" :disabled="!canSend" @click="send">{{ busy === 'sms' ? '正在发送' : cooldown ? `${cooldown} 秒后重发` : '发送短信' }}</Button></div><FieldDescription>{{ minutes(remaining) }} 内完成登录</FieldDescription></Field>
  </template>
  <!-- Stays in place while the steps change, so the check never loses its element. -->
  <div v-show="active && needsCaptcha" ref="holder" />
  <FieldError v-if="error">{{ error }}</FieldError><p v-else-if="notice" role="status">{{ notice }}</p>
  <div class="flex flex-wrap items-center gap-2"><Button type="submit" :disabled="active ? !canLogin : !canStart"><Spinner v-if="busy === 'session' || busy === 'login'" data-icon="inline-start" />{{ active ? busy === 'login' ? '正在登录' : '登录并保存' : busy === 'session' ? '正在准备' : session ? '重新开始' : '下一步' }}</Button><slot /><span v-if="!active && cooldown" class="text-muted-foreground">{{ cooldown }} 秒后可以重试</span></div>
</template>
