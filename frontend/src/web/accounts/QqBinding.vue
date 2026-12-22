<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { CopyIcon } from '@lucide/vue'
import { toast } from 'vue-sonner'
import { subscribeSessionInvalidation } from '../../http-client.js'
import { generateQqLinkCode, listQqLinks, unlinkQqLink } from '../../qq-api.js'
import { displayBeijing } from '../../time.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import { confirm } from '@/app/confirm.js'

const code = ref(''), expires = ref(''), links = ref([]), busy = ref(false), error = ref('')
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
  if (await confirm({ title: `解除${name}的绑定？`, text: '解除后，这个 QQ 不能再查询你的数据。已有数据和聊天记录不会删除。', action: '解除绑定' })) run(async current => { await unlinkQqLink(link.link_id); await load(current) })
}
const nameOf = (link, index) => `${link.identity.scene === 'group' ? '群聊' : '私聊'} ${index + 1}`
onMounted(() => run(load)); onBeforeUnmount(() => { stop(); clear() })
</script>
<template>
  <Block title="QQ 绑定">
    <template #actions><Button size="sm" variant="ghost" :disabled="busy" @click="run(load)">刷新</Button></template>
    <p class="max-w-prose">生成绑定码，在群里 @ 机器人发送下面的指令。群里查询的昵称、角色和记录，群成员都能看到。</p>
    <div class="mt-3 flex flex-wrap items-center gap-3"><template v-if="code"><output class="bg-card rounded-md border px-4 py-2 text-xl font-semibold tracking-wider">绑定 {{ code }}</output><Button variant="outline" @click="copy"><CopyIcon data-icon="inline-start" />复制指令</Button><Button variant="ghost" :disabled="busy" @click="generate">换一个</Button></template><Button v-else :disabled="busy" @click="generate">生成绑定码</Button></div>
    <p v-if="code" class="text-muted-foreground mt-2 text-[13px]">2 分钟内有效，只能用一次，{{ displayBeijing(expires) }} 过期。用之前不要发给别人。</p>
    <p v-if="error" role="alert" class="text-destructive mt-2">{{ error }}</p>
    <ul class="mt-3 border-t"><li v-for="(link, index) in links" :key="link.link_id" class="flex items-start justify-between gap-3 border-b py-2.5"><div class="min-w-0"><p class="font-medium">{{ nameOf(link, index) }}</p><details class="text-muted-foreground text-[13px]"><summary class="cursor-pointer">绑定标识</summary><p class="[overflow-wrap:anywhere]">群 {{ link.identity.group_openid || '无' }}，发送者 {{ link.identity.sender_openid }}</p></details></div><Button size="sm" variant="ghost" :disabled="busy" @click="unlink(link, nameOf(link, index))">解除</Button></li></ul>
    <p v-if="!links.length" class="text-muted-foreground py-3">还没有绑定的 QQ。</p>
  </Block>
</template>
