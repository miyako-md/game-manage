<script setup>
import { computed } from 'vue'
import { collectionState } from '../../snapshot-state.js'
import { friendlyDataError } from '../../cloud-display.js'
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from '@/components/ui/empty'
import { Skeleton } from '@/components/ui/skeleton'
import Notice from './Notice.vue'
import { readAt } from '@/app/format.js'
/**
 * Decides whether one snapshot can be shown, and says what is wrong with it. The slot renders the
 * payload; it is left out while nothing was read. `empty` overrules the check for “read, but nothing in it”.
 */
const props = defineProps({ snapshot: { type: Object, default: null }, empty: { type: Boolean, default: undefined }, name: { type: String, default: '数据' }, emptyText: { type: String, default: '' }, now: { type: Number, default: () => Date.now() }, quiet: Boolean })
const payload = computed(() => props.snapshot?.payload ?? null)
const nothing = computed(() => props.empty ?? (payload.value == null || (Array.isArray(payload.value) && !payload.value.length)))
const failed = computed(() => props.snapshot?.readError || props.snapshot?.error || props.snapshot?.poll_status?.error || collectionState(props.snapshot) === 'failed')
const reason = computed(() => friendlyDataError(props.snapshot?.readError || props.snapshot?.error || props.snapshot?.poll_status?.error, props.snapshot?.state))
</script>
<template>
  <div v-if="payload == null && snapshot?.reading" role="status" class="flex flex-col gap-3 py-2"><span class="sr-only">正在读取{{ name }}</span><Skeleton class="h-5 w-40" /><Skeleton class="h-24 w-full" /></div>
  <Empty v-else-if="nothing" class="border"><EmptyHeader><EmptyTitle>{{ failed ? `${name}读取失败` : payload == null ? `还没有${name}` : emptyText || `没有${name}` }}</EmptyTitle><EmptyDescription>{{ failed ? reason || '稍后再试。' : payload == null ? '点“同步”后显示。' : '来源读取成功，但没有这项内容。' }}</EmptyDescription></EmptyHeader></Empty>
  <template v-else>
    <Notice v-if="!quiet && (failed || snapshot?.stale)" class="mb-4" :title="`${name}没有更新`">{{ [reason, `显示${readAt(snapshot?.fetched_at, now)}读取的数据`].filter(Boolean).join(' ') }}</Notice>
    <slot />
  </template>
</template>
