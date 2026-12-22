<script setup>
import { computed } from 'vue'
import { endfieldProviderLabel, endfieldSourceLabel } from '../../../endfield-accounts.js'
import { Button } from '@/components/ui/button'
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyTitle } from '@/components/ui/empty'
import { useGame } from '../use-game.js'
/** Which authorization this page lacks and what it adds. Several unpaired entries are listed: the reader chooses, nothing is guessed. */
const props = defineProps({ need: { type: String, required: true }, shows: { type: String, required: true } })
const { sources, workspace } = useGame(), { endfieldCandidates, choose } = workspace
const label = computed(() => endfieldProviderLabel(props.need)), candidates = computed(() => endfieldCandidates.value[props.need] || [])
const oneClick = computed(() => props.need === 'skland' && !!sources.value.hypergryph)
</script>
<template>
  <Empty class="border" role="note" aria-label="终末地授权引导">
    <template v-if="candidates.length > 1">
      <EmptyHeader><EmptyTitle>请选择对应的角色</EmptyTitle><EmptyDescription>当前角色没有配对的{{ label }}，而{{ label }}有 {{ candidates.length }} 个入口，无法判断哪一个是同一角色。</EmptyDescription></EmptyHeader>
      <EmptyContent><div class="flex flex-wrap justify-center gap-2"><Button v-for="choice in candidates" :key="choice.key" variant="outline" @click="choose('endfield', choice.key)">{{ endfieldSourceLabel(choice) }}，{{ endfieldProviderLabel(choice.account.provider) }}</Button></div></EmptyContent>
    </template>
    <template v-else>
      <EmptyHeader><EmptyTitle>需要{{ label }}授权</EmptyTitle><EmptyDescription>当前角色还没有连接{{ label }}。连接后，这里显示{{ shows }}。<template v-if="oneClick">你已有鹰角授权，可以在账号页一键连接。</template></EmptyDescription></EmptyHeader>
      <EmptyContent><Button as="a" :href="need === 'skland' ? '#/accounts?focus=skland' : '#/accounts?login=endfield'">{{ oneClick ? '一键连接森空岛档案' : `连接${label}` }}</Button></EmptyContent>
    </template>
  </Empty>
</template>
