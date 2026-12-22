<script setup>
import { computed, toRef } from 'vue'
import { gachaDigests } from '../../overview-data.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import { date, until } from '@/app/format.js'
import { gameOf } from '@/app/games.js'
import { gameAddress } from '@/app/router.js'
import { useWorkspace } from '@/app/workspace.js'
import { gapText, useDrawPlans } from './plans.js'

const props = defineProps({ cards: { type: Array, required: true }, now: { type: Number, required: true } })
const { user, overview, refreshing, choose, go } = useWorkspace()
const plans = useDrawPlans({ cards: toRef(props, 'cards'), user, now: toRef(props, 'now'), refreshing })
const digests = computed(() => Object.fromEntries(gachaDigests(props.cards, overview.snapshots.value, overview.accounts.value).map(digest => [digest.gameId, digest])))
const rows = computed(() => plans.value.map(plan => ({ ...plan, card: props.cards.find(card => card.game_id === plan.game), digest: digests.value[plan.game] })))
// The plan shown here is that of the default character, so the game page must open on it.
async function open(game) { await choose(game, props.cards.find(card => card.game_id === game).entry.key); go(gameAddress(game, 'gacha')) }
</script>
<template>
  <Block title="抽卡">
    <ul>
      <li v-for="row in rows" :key="row.game" class="border-b py-3 first:pt-1">
        <div class="flex items-center gap-2.5"><LineBadge :game="row.game" /><span class="font-medium">{{ gameOf(row.game).display_name }}</span><Button variant="link" size="sm" class="ml-auto h-auto px-0" :aria-label="`${gameOf(row.game).display_name}的抽卡规划`" @click="open(row.game)">{{ row.state === 'ready' ? '规划' : '设置规划' }}</Button></div>
        <p v-if="row.state === 'loading'" class="text-muted-foreground mt-1.5 text-[13px]">正在读取规划</p>
        <p v-else-if="row.state === 'failed'" class="text-destructive mt-1.5 text-[13px]">规划读取失败，点“更新显示”重试。</p>
        <p v-else-if="row.state === 'none'" class="text-muted-foreground mt-1.5 text-[13px]">需要有效的游戏授权才能读取规划。</p>
        <p v-else-if="row.state === 'empty'" class="text-muted-foreground mt-1.5 text-[13px]">填写抽卡资源后，显示可抽次数和目标差额。</p>
        <template v-else>
          <dl class="mt-1.5 flex flex-wrap gap-x-4 gap-y-0.5"><div v-for="pool in row.capacity" :key="pool.label" class="flex items-baseline gap-1.5"><dt class="text-muted-foreground text-[13px]">{{ pool.label }}</dt><dd class="font-semibold">{{ pool.value }}</dd></div></dl>
          <p v-if="row.goal" class="mt-1 text-[13px]"><span class="font-medium">{{ row.goal.name }}</span>：{{ gapText(row.goal) }}，{{ until(row.goal.deadline, now) }}截止</p>
          <p v-else class="text-muted-foreground mt-1 text-[13px]">{{ row.ended ? '已有目标都已截止。' : '还没有设置目标。' }}</p>
          <p v-for="goal in row.urgent.filter(goal => goal !== row.goal)" :key="goal.name + goal.deadline" class="text-now mt-1 text-[13px]">{{ goal.name }}：{{ until(goal.deadline, now) }}截止</p>
        </template>
        <p v-if="row.digest" class="text-muted-foreground mt-1.5 text-[13px]">{{ row.digest.scope || '全部卡池' }}共 {{ row.digest.total.toLocaleString('zh-CN') }} 抽<template v-for="stat in row.digest.stats" :key="stat.label">，{{ stat.label }} {{ stat.value ?? '—' }}</template><template v-if="row.digest.latest">。最近是{{ row.digest.latest.name }}（{{ row.digest.latest.detail }}<template v-if="row.digest.latest.time">，{{ date(row.digest.latest.time) }}</template>）</template></p>
      </li>
    </ul>
    <p class="text-muted-foreground mt-2 text-xs">各池按已校准的余额分别估算，不能相加。≥ 表示部分余额未知，只能给出下限。</p>
  </Block>
</template>
