<script setup>
import { watch } from 'vue'
import { toast } from 'vue-sonner'
import { Button } from '@/components/ui/button'
import { Field, FieldDescription, FieldGroup, FieldLabel } from '@/components/ui/field'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import OutLink from '@/components/OutLink.vue'
import { GAMES, linkedGameOf } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import LoginFields from './LoginFields.vue'
import { useGameLogin } from './login.js'

/** Part of the page and not a dialog: the security check of 库街区 draws its own window, which a dialog would lock out. */
const props = defineProps({ wanted: { type: String, default: '' } })
const emit = defineEmits(['done', 'close'])
const { dashboard } = useWorkspace()
const SOURCES = { wuthering_waves: '库街区', nte: '塔吉多', endfield: '鹰角通行证' }, CHANNELS = [['official', '官服'], ['bilibili', 'B 服']]
const login = useGameLogin({ onDone({ game, channel }) {
  toast.success(`${linkedGameOf(game).display_name}授权成功`, { description: game === 'endfield' ? `${channel === 'official' ? '官服' : 'B 服'}已保存。可以在下面连接森空岛，查看理智和干员。` : '数据会在后台同步，稍后在游戏页查看。' })
  dashboard.loadAccounts(); emit('done')
} })
const { game, channel, busy, submit } = login
watch(() => props.wanted, value => { if (linkedGameOf(value)) login.choose(value) }, { immediate: true })
</script>
<template>
  <form aria-labelledby="login-title" @submit.prevent="submit">
    <h2 id="login-title" class="title text-xl">登录{{ SOURCES[game] }}</h2>
    <p class="text-muted-foreground mt-0.5">用游戏绑定的手机号验证。验证码只用于这次登录，不会保存。</p>
    <FieldGroup class="mt-4">
      <Field><FieldLabel id="login-game">游戏</FieldLabel><ToggleGroup :model-value="game" type="single" variant="outline" class="w-fit!" aria-labelledby="login-game" :disabled="!!busy" @update:model-value="value => { if (value && value !== game) login.choose(value) }"><ToggleGroupItem v-for="row in GAMES" :key="row.game_id" :value="row.game_id" class="px-4">{{ row.display_name }}</ToggleGroupItem></ToggleGroup></Field>
      <Field v-if="game === 'endfield'"><FieldLabel id="login-channel">游戏渠道</FieldLabel><ToggleGroup :model-value="channel" type="single" variant="outline" class="w-fit!" aria-labelledby="login-channel" :disabled="!!busy" @update:model-value="value => { if (value) login.chooseChannel(value) }"><ToggleGroupItem v-for="[id, label] in CHANNELS" :key="id" :value="id" class="px-4">{{ label }}</ToggleGroupItem></ToggleGroup><FieldDescription>官服和 B 服都用鹰角通行证的手机号接收短信。</FieldDescription></Field>
      <div v-if="game === 'endfield' && channel === 'bilibili'" class="text-[13px]"><p class="font-medium">第一次登录 B 服前，先在鹰角官网绑定游戏角色：</p><ol class="mt-1 list-decimal pl-5"><li>打开<OutLink href="https://user.hypergryph.com/bindCharacters?game=endfield">鹰角角色绑定页面</OutLink>，登录鹰角通行证。</li><li>选择 bilibili 服，填写游戏 UID，用游戏内邮件里的验证码完成绑定。</li><li>回到这里，用该通行证的手机号登录。不需要填写 B 站的登录信息。</li></ol></div>
      <LoginFields :login="login"><Button type="button" variant="outline" :disabled="!!busy" @click="login.reset(); emit('close')">取消</Button></LoginFields>
    </FieldGroup>
  </form>
</template>
