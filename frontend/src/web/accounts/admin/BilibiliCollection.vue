<script setup>
import { computed, ref } from 'vue'
import { getCloudBilibiliSources, refreshCloudBilibiliSource } from '../../../cloud-bilibili-api.js'
import { formatTime } from '../../../dashboard.js'
import { Button } from '@/components/ui/button'
import LineBadge from '@/components/LineBadge.vue'
import { gameOf } from '@/app/games.js'
import SettingRow from '../SettingRow.vue'
import MoreButton from './MoreButton.vue'
import { useJobWatch } from './watch-job.js'

const QUEUE = { queued: '已排队', running: '正在更新', backoff: '稍后再试', cooldown: '等待下次更新', idle: '待更新' }, RESULT = { ok: '最近一次成功', error: '最近一次没有成功，已有记录保留', running: '正在读取动态' }
const PROBLEM = { source_busy: '这个游戏正在同步或排队，请稍候。', source_backoff: '来源暂时不可用，请到可重试的时间再试。' }
const isRunning = source => ['queued', 'running'].includes(source.queue_state), started = new Map()
const { status, error, message, busy, paused, check, act } = useJobWatch({
  failure: '无法读取采集状态，请手动检查。', running: value => value.sources.some(isRunning),
  async read(signal) { const value = await getCloudBilibiliSources(signal); if (!Array.isArray(value.sources)) throw new Error(); return value },
  received(value) {
    for (const source of value.sources) {
      if (started.has(source.game_id) && !isRunning(source)) {
        message.value = source.last_success && source.last_success !== started.get(source.game_id) ? '采集完成，更新显示后可以在公告和日历里看到。' : source.status === 'error' ? '采集失败，已有记录保留。' : '任务已结束，请核对最近成功的时间。'
        started.delete(source.game_id)
      }
      if (isRunning(source) && !started.has(source.game_id)) started.set(source.game_id, source.last_success)
    }
  },
})
const sources = computed(() => status.value?.sources || [])
const blocked = source => busy.value || isRunning(source) || ['backoff', 'cooldown'].includes(source.queue_state)
const refresh = (source, backfill) => blocked(source) || act(async (signal, current) => {
  await refreshCloudBilibiliSource(source.game_id, backfill, signal)
  if (current()) { started.set(source.game_id, source.last_success); await check() }
}, problem => PROBLEM[problem.detail] || '无法提交任务，请稍后重试。')
const count = value => value ?? '未知', open = ref(false), stateOf = source => QUEUE[source.queue_state] || '状态未知', nameOf = source => gameOf(source.game_id)?.display_name || source.game_id
const summary = computed(() => sources.value.length ? sources.value.map(source => `${nameOf(source)}${stateOf(source)}`).join('，') : status.value ? '没有配置采集来源' : '正在读取采集状态')
</script>
<template>
  <SettingRow name="B 站动态采集" :note="error || summary" :warn="!!error">
    <Button size="sm" variant="outline" :disabled="busy" @click="check">检查状态</Button><MoreButton v-if="sources.length" v-model="open" of="B 站动态采集" />
    <template v-if="open || message || paused" #more>
      <p v-if="message" role="status" class="pb-2">{{ message }}</p><p v-if="paused && !error" class="text-muted-foreground pb-2 text-[13px]">已停止自动刷新，点“检查状态”继续。</p>
      <template v-if="open"><p class="text-muted-foreground pb-1 text-[13px]">平时自动更新。历史不完整时会自动回补，手动回补读取近 60 天。</p>
      <ul><li v-for="source in sources" :key="source.game_id" class="border-t py-3">
        <div class="flex flex-wrap items-center gap-x-2.5 gap-y-2"><LineBadge :game="source.game_id" /><p class="min-w-40 flex-1"><span class="font-medium">{{ nameOf(source) }}</span>，{{ stateOf(source) }}</p><Button size="sm" variant="outline" :disabled="blocked(source)" @click="refresh(source, false)">采集新动态</Button><Button size="sm" variant="outline" :disabled="blocked(source)" @click="refresh(source, true)">回补 60 天</Button></div>
        <p class="text-muted-foreground mt-1 text-[13px]">{{ [RESULT[source.status] || '等待首次更新', source.last_success && `最近成功 ${formatTime(source.last_success)}`, `已收录公告 ${count(source.article_count)} 条`, source.queue_state === 'backoff' && `${formatTime(source.next_retry * 1000)} 可以重试`, source.queue_state === 'cooldown' && `${formatTime(source.next_retry * 1000)} 再更新`].filter(Boolean).join('，') }}</p>
        <details class="text-muted-foreground text-[13px]"><summary class="cursor-pointer">详情</summary><p>{{ [`来源 UID ${count(source.uid)}`, `读取 ${count(source.pages)} 页`, `保存 ${count(source.total)} 条`, source.history_complete ? '历史已补全' : '历史还没有补全', `连续失败 ${count(source.failures)} 次`, source.http_status && `HTTP ${source.http_status}`, source.business_code !== undefined && `业务码 ${source.business_code}`, source.last_attempt && `最近尝试 ${formatTime(source.last_attempt)}`].filter(Boolean).join('，') }}</p></details>
      </li></ul></template>
    </template>
  </SettingRow>
</template>
