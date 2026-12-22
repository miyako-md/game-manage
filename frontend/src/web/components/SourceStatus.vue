<script setup>
import { capabilityLabel, cloudStateLabel, friendlyDataError } from '../../cloud-display.js'
import { hasFreshPublicFallback } from '../../snapshot-state.js'
import { displayBeijing } from '../../time.js'
/** When each part of the page was last read, and how its sources answered. rows: [label or capability, snapshot]. */
defineProps({ rows: { type: Array, required: true }, formatTime: { type: Function, default: displayBeijing } })
const SOURCES = { bilibili: 'B 站', community: '社区', official: '官方', news: '原生资讯', announcement: '原生公告' }
const sources = snapshot => { const all = snapshot?.source_statuses || snapshot?.poll_status?.source_statuses || {}; return Array.isArray(all) ? all : Object.entries(all).map(([source, row]) => ({ source, ...row })) }
const stateOf = snapshot => snapshot?.reading ? '正在读取' : hasFreshPublicFallback(snapshot) ? '部分来源不可用，显示可用来源的数据' : snapshot ? cloudStateLabel(snapshot.state) : '未读取'
const details = snapshot => [snapshot?.stale && '可能过期', snapshot?.complete === false && '尚不完整', snapshot?.poll_status?.consecutive_failures && `连续失败 ${snapshot.poll_status.consecutive_failures} 次`, snapshot?.version && `版本 ${snapshot.version}`].filter(Boolean).join('，')
const label = key => /^[a-z]+$/.test(key) ? capabilityLabel(key) : key
</script>
<template>
  <ul class="grid gap-x-8 text-[13px] sm:grid-cols-2">
    <li v-for="[key, snapshot] in rows" :key="key" class="border-b py-2">
      <p class="flex justify-between gap-3"><span class="font-medium">{{ label(key) }}</span><span class="text-muted-foreground text-right">{{ snapshot?.fetched_at ? formatTime(snapshot.fetched_at) : '时间未提供' }}</span></p>
      <p class="text-muted-foreground">{{ [stateOf(snapshot), details(snapshot)].filter(Boolean).join('，') }}</p>
      <p v-if="snapshot?.error || snapshot?.poll_status?.error" class="text-destructive">{{ friendlyDataError(snapshot.error || snapshot.poll_status.error, snapshot.state) }}</p>
      <p v-for="row in sources(snapshot)" :key="row.source" class="text-muted-foreground">{{ row.source_name || SOURCES[row.source] || row.source || '来源' }}：{{ cloudStateLabel(row.state) }}{{ row.stale ? '，可能过期' : '' }}{{ row.fetched_at || row.last_success_at ? `，${formatTime(row.fetched_at || row.last_success_at)}` : '' }}</p>
    </li>
  </ul>
</template>
