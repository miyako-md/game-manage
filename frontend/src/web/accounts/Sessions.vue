<script setup>
import { onMounted, ref } from 'vue'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import { confirm } from '@/app/confirm.js'
import { readAt } from '@/app/format.js'
import { useWorkspace } from '@/app/workspace.js'
const { state, route, now, endSession } = useWorkspace()
const busy = ref(''), error = ref(''), panel = ref(null)
async function revoke(session, name) {
  if (busy.value || !await confirm({ title: `撤销${name}？`, text: '使用它的设备需要重新登录。如果是当前设备，会立即退出。', action: '撤销会话' })) return
  busy.value = session.session_id
  error.value = await endSession(session.session_id); busy.value = ''
}
const nameOf = session => `${readAt(session.created_at, now.value)} 登录的会话`
// #/sessions is an address of its own in the current site; here it leads to this part of the page.
onMounted(() => { if (route.value.section === 'sessions') panel.value?.scrollIntoView({ block: 'start' }) })
</script>
<template>
  <div ref="panel" class="scroll-mt-20"><Block title="登录会话" note="登录过本站的设备">
    <p v-if="error" role="alert" class="text-destructive">{{ error }}</p>
    <ul><li v-for="session in state.sessions" :key="session.session_id" class="flex items-center justify-between gap-3 border-b py-2.5"><p><span class="block font-medium">{{ readAt(session.created_at, now) }} 登录</span><span class="text-muted-foreground text-[13px]">{{ readAt(session.expires_at, now) }} 过期</span></p><Button size="sm" variant="ghost" :disabled="!!busy" :aria-label="`撤销${nameOf(session)}`" @click="revoke(session, nameOf(session))">{{ busy === session.session_id ? '正在撤销' : '撤销' }}</Button></li></ul>
    <p v-if="!state.sessions.length" class="text-muted-foreground border-b py-4">正在读取会话</p>
  </Block></div>
</template>
