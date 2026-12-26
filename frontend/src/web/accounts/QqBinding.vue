<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { CopyIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { subscribeSessionInvalidation } from '../../http-client.js'
import { generateQqLinkCode, listQqLinks, unlinkQqLink } from '../../qq-api.js'
import { displayBeijing } from '../../time.js'
import { Button } from '@/components/ui/button'
import { confirm } from '@/app/confirm.js'
import { refocus } from './focus.js'
import SettingRow from './SettingRow.vue'
import SettingsPanel from './SettingsPanel.vue'

const emit = defineEmits(['unlinked'])
const code = ref(''), expires = ref(''), links = ref([]), busy = ref(false), error = ref(''), panel = ref(null)
let generation = 0
function clear() { generation++; code.value = expires.value = error.value = ''; links.value = []; busy.value = false }
const stop = subscribeSessionInvalidation(clear)
async function run(action) {
  if (busy.value) return
  const mine = generation, current = () => mine === generation
  busy.value = true; error.value = ''
  try { await action(current) } catch (failure) { if (current() && failure.name !== 'AbortError') error.value = failure.message } finally { if (current()) busy.value = false }
}
async function load(current) { const data = await listQqLinks(); if (current()) links.value = data.links || [] }
const generate = () => run(async current => { const data = await generateQqLinkCode(); if (!current()) return; code.value = data.code; expires.value = data.expires_at; await load(current) })
async function copy() { try { await navigator.clipboard.writeText(`绑定 ${code.value}`); toast.success('绑定指令已复制') } catch { error.value = '无法自动复制，请手动复制上面的指令。' } }
async function unlink(link, name) {
  if (!await confirm({ title: `解除${name}的绑定？`, text: '解除后，这个 QQ 不能再查询你的数据，通过此绑定开启的自动签到将暂停。已有数据和聊天记录不会删除。在 QQ 里建的账号没有密码，解除后要重新绑定才能再进来。', action: '解除绑定' })) return
  await run(async current => {
    await unlinkQqLink(link.link_id)
    if (!current()) return
    emit('unlinked')
    await load(current)
  })
  refocus(() => panel.value?.$el)
}
const nameOf = (link, index) => `${link.identity.scene === 'group' ? '群聊' : '私聊'} ${index + 1}`
onMounted(() => run(load)); onBeforeUnmount(() => { stop(); clear() })
</script>
<template>
  <SettingsPanel ref="panel" title="QQ 机器人" tabindex="-1" class="outline-none">
    <template #actions><Button size="sm" variant="ghost" class="text-muted-foreground" :disabled="busy" @click="run(load)">刷新</Button></template>
    <SettingRow name="绑定 QQ" note="生成绑定码，在群里 @ 机器人发送。群里查到的昵称、角色和记录，群成员都能看到。">
      <Button v-if="!code" variant="outline" :disabled="busy" @click="generate">生成绑定码</Button>
      <template v-if="code || error" #more>
        <div v-if="code" class="flex flex-wrap items-center gap-2.5"><output class="bg-muted rounded-lg px-4 py-2 text-xl font-semibold tracking-wider">绑定 {{ code }}</output><Button variant="outline" @click="copy"><CopyIcon data-icon="inline-start" />复制指令</Button><Button variant="ghost" :disabled="busy" @click="generate">换一个</Button></div>
        <p v-if="code" class="text-muted-foreground mt-2 text-[13px]">2 分钟内有效，只能用一次，{{ displayBeijing(expires) }} 过期。用之前不要发给别人。</p>
        <p v-if="error" role="alert" class="text-destructive" :class="code && 'mt-2'">{{ error }}</p>
      </template>
    </SettingRow>
    <SettingRow v-for="(link, index) in links" :key="link.link_id" :name="nameOf(link, index)">
      <template #note><details class="text-muted-foreground mt-0.5 text-[13.5px]"><summary class="cursor-pointer">已绑定，查看标识</summary><p class="[overflow-wrap:anywhere]">群 {{ link.identity.group_openid || '无' }}，发送者 {{ link.identity.sender_openid }}</p></details></template>
      <Button size="sm" variant="outline" :disabled="busy" :aria-label="`解除${nameOf(link, index)}的绑定`" @click="unlink(link, nameOf(link, index))">解除</Button>
    </SettingRow>
    <p v-if="!links.length" class="text-muted-foreground border-t py-3.5 text-[13.5px]">还没有绑定的 QQ。</p>
  </SettingsPanel>
</template>
