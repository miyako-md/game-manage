<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ChevronDownIcon, DownloadIcon } from '@lucide/vue'
import { COLLECT_LABELS, createCollectController } from '../../cloud-collect.js'
import { requestJson } from '../../http-client.js'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { readAt } from '@/app/format.js'
import { gameOf } from '@/app/games.js'

/** Administrators: one line that says whether the site's own jobs run. What needs attention is named below it; the rest on demand. */
const props = defineProps({ now: { type: Number, required: true } })
const emit = defineEmits(['collected'])
const collect = createCollectController({ onDone: () => emit('collected') })
const STATES = { ok: '正常', unknown: '待确认', warning: '需处理', disabled: '未启用' }
const data = ref(null), failed = ref(false), open = ref(false), controller = new AbortController()
const rows = computed(() => data.value ? [
  ...Object.entries(data.value.games || {}).map(([game, item]) => ({ ...item, name: `${gameOf(game)?.display_name || game}日历`, message: item.issues?.join('，') || (item.state === 'ok' ? '检查通过' : '等待采集检查') })),
  { ...data.value.queue, name: 'QQ 群通知' }, { ...data.value.backup, name: '每日备份' },
] : [])
const attention = computed(() => rows.value.filter(row => row.state === 'warning').map(row => row.name)), shown = computed(() => open.value ? rows.value : rows.value.filter(row => row.state === 'warning'))
let timer
async function read() {
  try { data.value = await requestJson('/api/admin/dashboard-status', { signal: controller.signal }); failed.value = false } catch { failed.value = true }
  if (!controller.signal.aborted) timer = setTimeout(read, 120000)
}
onMounted(read)
onBeforeUnmount(() => { controller.abort(); clearTimeout(timer); collect.dispose() })
</script>
<template>
  <section class="panel px-4 py-2.5 md:px-5" aria-labelledby="site-status">
    <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
      <h2 id="site-status" class="font-semibold">站点运行</h2><span class="text-muted-foreground text-[13px]">仅管理员可见</span>
      <p class="min-w-40 flex-1 text-[13px]" :class="failed || attention.length ? 'text-destructive font-medium' : 'text-muted-foreground'">{{ failed ? `暂时无法读取运行状态${data ? '，这是上次的结果' : ''}` : !data ? '正在读取' : attention.length ? `${attention.join('、')}需要处理` : rows.some(row => row.state === 'unknown') ? '有待确认的项目' : '没有发现异常' }}</p>
      <div class="flex items-center gap-1.5"><Button v-if="rows.length" size="sm" variant="ghost" :aria-expanded="open" @click="open = !open">{{ open ? '收起' : '全部状态' }}<ChevronDownIcon data-icon="inline-end" class="transition-transform" :class="open && 'rotate-180'" /></Button><Button size="sm" variant="outline" :disabled="collect.state.busy" title="采集全部游戏的公告和活动，并回补近 60 天的 B 站动态" @click="collect.start()"><Spinner v-if="collect.state.busy" data-icon="inline-start" /><DownloadIcon v-else data-icon="inline-start" />{{ collect.state.busy ? '正在采集' : '采集与回补' }}</Button></div>
    </div>
    <div v-if="collect.state.error || collect.state.message || collect.state.games.length" class="border-t py-2 text-[13px]">
      <p v-if="collect.state.error" role="alert" class="text-destructive">{{ collect.state.error }}</p>
      <ul v-if="collect.state.games.length" class="flex flex-wrap gap-x-5 gap-y-1"><li v-for="game in collect.state.games" :key="game.game_id"><span class="font-medium">{{ game.name }}</span> {{ COLLECT_LABELS[game.progress] }}</li></ul>
      <p v-if="collect.state.privateRequested" class="text-muted-foreground">已同时请求刷新本人账号的 {{ collect.state.privateRequested }} 项数据。</p>
      <p role="status">{{ collect.state.message }}</p>
    </div>
    <ul v-if="shown.length" class="mt-1 grid gap-x-8 border-t pt-1 text-[13px]" :class="open && 'sm:grid-cols-2 xl:grid-cols-3'"><li v-for="row in shown" :key="row.name" class="flex items-start justify-between gap-3 py-1.5"><span class="min-w-0 [overflow-wrap:anywhere]"><b class="font-medium">{{ row.name }}</b><span class="text-muted-foreground">，{{ [row.message, row.recovery].filter(Boolean).join('。') }}<template v-if="row.checked_at">，{{ readAt(row.checked_at, now) }}检查</template></span></span><span class="shrink-0" :class="row.state === 'warning' && 'text-destructive font-medium'">{{ STATES[row.state] || row.state }}</span></li></ul>
  </section>
</template>
