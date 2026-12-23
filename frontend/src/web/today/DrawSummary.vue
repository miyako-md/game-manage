<script setup>
import { computed, toRef } from 'vue'
import { gachaDigests } from '../../overview-data.js'
import { Button } from '@/components/ui/button'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import { until } from '@/app/format.js'
import { gameOf } from '@/app/games.js'
import { gameAddress } from '@/app/router.js'
import { useWorkspace } from '@/app/workspace.js'
import { gapText, useDrawPlans } from './plans.js'

const props = defineProps({ cards: { type: Array, required: true }, now: { type: Number, required: true } })
const { user, overview, refreshing, choose, go } = useWorkspace()
const plans = useDrawPlans({ cards: toRef(props, 'cards'), user, now: toRef(props, 'now'), refreshing })
const digests = computed(() => Object.fromEntries(gachaDigests(props.cards, overview.snapshots.value, overview.accounts.value).map(digest => [digest.gameId, digest])))
const rows = computed(() => plans.value.map(plan => ({ ...plan, card: props.cards.find(card => card.game_id === plan.game), digest: digests.value[plan.game] })))
const NOTES = { loading: '正在读取规划', failed: '规划读取失败，点“更新显示”重试。', none: '需要有效的游戏授权才能读取规划。', empty: '填写抽卡资源后，显示可抽次数。' }
// The plan shown here is that of the default character, so the game page must open on it.
async function open(game) { await choose(game, props.cards.find(card => card.game_id === game).entry.key); go(gameAddress(game, 'gacha')) }
</script>
<template>
  <Block title="抽卡" note="各池分别估算，不能相加">
    <ul>
      <li v-for="row in rows" :key="row.game" class="grid grid-cols-[1.75rem_minmax(0,1fr)_auto] items-start gap-x-2.5 border-b py-2 first:pt-0.5 last:border-b-0 last:pb-0.5">
        <LineBadge :game="row.game" class="size-6" />
        <div class="min-w-0 text-[13px]">
          <p class="text-[15px] leading-6 font-semibold">{{ gameOf(row.game).display_name }}</p>
          <p v-if="row.state === 'ready'" class="flex flex-wrap items-baseline gap-x-3"><span class="sr-only">还可以抽</span><span v-for="pool in row.capacity" :key="pool.label" class="text-muted-foreground">{{ pool.label }} <b class="num text-foreground text-lg leading-tight">{{ pool.value }}</b></span></p>
          <p v-else-if="row.state !== 'empty' || !row.digest" class="text-muted-foreground" :class="row.state === 'failed' && 'text-destructive'">{{ NOTES[row.state] }}</p>
          <template v-if="row.state === 'ready'">
            <p v-if="row.goal"><span class="font-medium">{{ row.goal.name }}</span>：{{ gapText(row.goal) }}，{{ until(row.goal.deadline, now) }}截止</p>
            <p v-else class="text-muted-foreground">{{ row.ended ? '已有目标都已截止。' : '还没有设置目标。' }}</p>
            <p v-for="goal in row.urgent.filter(goal => goal !== row.goal)" :key="goal.name + goal.deadline" class="text-now">{{ goal.name }}：{{ until(goal.deadline, now) }}截止</p>
          </template>
          <p v-if="row.digest" class="text-muted-foreground">{{ row.digest.scope || '全部卡池' }}共 {{ row.digest.total.toLocaleString('zh-CN') }} 抽<template v-for="stat in row.digest.stats" :key="stat.label">，{{ stat.label }} {{ stat.value ?? '—' }}</template></p>
        </div>
        <Button variant="link" size="sm" class="h-6 px-0" :aria-label="`${gameOf(row.game).display_name}的抽卡规划`" @click="open(row.game)">{{ row.state === 'ready' ? '规划' : '设置规划' }}</Button>
      </li>
    </ul>
  </Block>
</template>
