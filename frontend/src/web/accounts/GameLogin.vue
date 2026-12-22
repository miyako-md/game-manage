<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { Spinner } from '@/components/ui/spinner'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import OutLink from '@/components/OutLink.vue'
import { GAMES, gameOf } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import { useGameLogin } from './login.js'

/** Part of the page and not a dialog: the security check of 库街区 draws its own window, which a dialog would lock out. */
const props = defineProps({ wanted: { type: String, default: '' } })
const emit = defineEmits(['done', 'close'])
const { dashboard } = useWorkspace()
const SOURCES = { wuthering_waves: '库街区', nte: '塔吉多', endfield: '鹰角通行证' }, CHANNELS = [['official', '官服'], ['bilibili', 'B 服']]
const holder = ref(null)
const login = useGameLogin({ holder, onDone({ game, channel }) {
  toast.success(`${gameOf(game).display_name}授权成功`, { description: game === 'endfield' ? `${channel === 'official' ? '官服' : 'B 服'}已保存。可以在下面连接森空岛，查看理智和干员。` : '数据会在后台同步，稍后在游戏页查看。' })
  dashboard.loadAccounts(); emit('done')
} })
const { game, channel, mobile, code, session, busy, error, notice, captchaState, needsCaptcha, validMobile, remaining, expired, cooldown, canStart, canSend, canLogin } = login
watch(() => props.wanted, value => { if (gameOf(value)) login.choose(value) }, { immediate: true })
const time = computed(() => `${Math.floor(remaining.value / 60)}:${String(remaining.value % 60).padStart(2, '0')}`)
const active = computed(() => !!session.value && !expired.value)
watch(notice, async text => { if (text) { await nextTick(); document.getElementById('login-code')?.focus() } })
const only = (value, length) => value.replace(/\D/g, '').slice(0, length)
</script>
<template>
  <form class="bg-card max-w-2xl rounded-lg border p-5" aria-labelledby="login-title" @submit.prevent="active ? login.login() : login.start()">
    <h3 id="login-title" class="text-base font-semibold">登录{{ SOURCES[game] }}</h3>
    <p class="text-muted-foreground mt-0.5">用游戏绑定的手机号验证。验证码只用于这次登录，不会保存。</p>
    <FieldGroup class="mt-4">
      <Field><FieldLabel id="login-game">游戏</FieldLabel><ToggleGroup :model-value="game" type="single" variant="outline" aria-labelledby="login-game" :disabled="!!busy" @update:model-value="value => { if (value && value !== game) login.choose(value) }"><ToggleGroupItem v-for="row in GAMES" :key="row.game_id" :value="row.game_id" class="px-4">{{ row.display_name }}</ToggleGroupItem></ToggleGroup></Field>
      <Field v-if="game === 'endfield'"><FieldLabel id="login-channel">游戏渠道</FieldLabel><ToggleGroup :model-value="channel" type="single" variant="outline" aria-labelledby="login-channel" :disabled="!!busy" @update:model-value="value => { if (value) login.chooseChannel(value) }"><ToggleGroupItem v-for="[id, label] in CHANNELS" :key="id" :value="id" class="px-4">{{ label }}</ToggleGroupItem></ToggleGroup><FieldDescription>官服和 B 服都用鹰角通行证的手机号接收短信。</FieldDescription></Field>
      <div v-if="game === 'endfield' && channel === 'bilibili'" class="text-[13px]"><p class="font-medium">第一次登录 B 服前，先在鹰角官网绑定游戏角色：</p><ol class="mt-1 list-decimal pl-5"><li>打开<OutLink href="https://user.hypergryph.com/bindCharacters?game=endfield">鹰角角色绑定页面</OutLink>，登录鹰角通行证。</li><li>选择 bilibili 服，填写游戏 UID，用游戏内邮件里的验证码完成绑定。</li><li>回到这里，用该通行证的手机号登录。不需要填写 B 站的登录信息。</li></ol></div>
      <Field :data-invalid="(!!mobile && mobile.length === 11 && !validMobile) || undefined"><FieldLabel for="login-mobile">手机号</FieldLabel><Input id="login-mobile" :model-value="mobile" type="tel" inputmode="numeric" autocomplete="tel-national" class="text-base" :readonly="!!busy" aria-describedby="login-mobile-hint" @update:model-value="value => mobile = only(value, 11)" /><FieldDescription id="login-mobile-hint">{{ mobile.length === 11 && !validMobile ? '请检查号码，需要中国大陆的手机号。' : '11 位中国大陆手机号' }}</FieldDescription></Field>
      <template v-if="active">
        <Field v-if="needsCaptcha"><FieldLabel>安全验证</FieldLabel><FieldDescription role="status">{{ { loading: '正在加载安全验证', ready: '请完成下面的安全验证', passed: '验证通过，可以发送短信' }[captchaState] }}</FieldDescription></Field>
        <Field><FieldLabel for="login-code">短信验证码</FieldLabel><div class="flex gap-2"><Input id="login-code" :model-value="code" inputmode="numeric" autocomplete="one-time-code" class="text-base tracking-widest" :readonly="!!busy" @update:model-value="value => code = only(value, 8)" /><Button type="button" variant="outline" class="shrink-0" :disabled="!canSend" @click="login.send">{{ busy === 'sms' ? '正在发送' : cooldown ? `${cooldown} 秒后重发` : '发送短信' }}</Button></div><FieldDescription>{{ time }} 内完成登录</FieldDescription></Field>
      </template>
      <!-- Stays in place while the steps change, so the check never loses its element. -->
      <div v-show="active && needsCaptcha" ref="holder" />
      <FieldError v-if="error">{{ error }}</FieldError><p v-else-if="notice" role="status">{{ notice }}</p>
    </FieldGroup>
    <div class="mt-5 flex flex-wrap items-center gap-2"><Button type="submit" :disabled="active ? !canLogin : !canStart"><Spinner v-if="busy === 'session' || busy === 'login'" data-icon="inline-start" />{{ active ? busy === 'login' ? '正在登录' : '登录并保存' : busy === 'session' ? '正在准备' : session ? '重新开始' : '下一步' }}</Button><Button type="button" variant="outline" :disabled="!!busy" @click="login.reset(); emit('close')">取消</Button><span v-if="!active && cooldown" class="text-muted-foreground">{{ cooldown }} 秒后可以重试</span></div>
  </form>
</template>
