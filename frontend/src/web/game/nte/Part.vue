<script setup>
import { computed } from 'vue'
import DataState from '@/components/DataState.vue'
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from '@/components/ui/empty'
import { useGame } from '../use-game.js'
/** One capability of the character. The slot gets its payload; an older shape is never misread. `empty` tells whether a payload has nothing to show. */
const props = defineProps({ cap: { type: String, required: true }, name: { type: String, required: true }, empty: Function, emptyText: String })
const { snapshots, now } = useGame()
const snapshot = computed(() => snapshots.value[props.cap]), payload = computed(() => snapshot.value?.payload ?? null)
const old = computed(() => payload.value !== null && payload.value.schema_version !== 1)
</script>
<template>
  <Empty v-if="old" class="border"><EmptyHeader><EmptyTitle>{{ name }}的格式已经更新</EmptyTitle><EmptyDescription>点“同步”重新读取后显示。</EmptyDescription></EmptyHeader></Empty>
  <DataState v-else :snapshot="snapshot" :name="name" :empty="payload && empty ? empty(payload) : undefined" :empty-text="emptyText" :now="now"><slot :data="payload" /></DataState>
</template>
