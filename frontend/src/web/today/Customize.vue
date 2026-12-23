<script setup>
import { ArrowDownIcon, ArrowUpIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import LineBadge from '@/components/LineBadge.vue'
import { useWorkspace } from '@/app/workspace.js'

// The keys belong to the current site (overview-planner.js); only the names are this page's own.
const MODULES = { hero: '首屏和时间线', tasks: '时刻表：日常与待办，今天还没做', events: '时刻表：活动和卡池，快截止的海报', games: '体力', gacha: '抽卡', deadlines: '截止分布', news: '公告' }
const open = defineModel('open', { type: Boolean })
const { planner, cards } = useWorkspace()
</script>
<template>
  <Dialog v-model:open="open"><DialogContent>
    <DialogHeader><DialogTitle>自定义今日</DialogTitle><DialogDescription>只保存在这个浏览器中，与原界面共用。</DialogDescription></DialogHeader>
    <fieldset><legend class="mb-1 font-medium">显示内容</legend><label v-for="(label, key) in MODULES" :key="key" class="flex min-h-10 items-center gap-2.5 border-b"><Checkbox :model-value="planner.shows(key)" :disabled="planner.isLastModule(key)" @update:model-value="planner.toggleModule(key)" />{{ label }}</label></fieldset>
    <div v-if="cards.length > 1"><p class="mb-1 font-medium">游戏顺序</p>
      <ol><li v-for="(card, index) in cards" :key="card.game_id" class="flex min-h-10 items-center gap-2.5 border-b"><LineBadge :game="card.game_id" /><span class="flex-1">{{ card.display_name }}</span><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :disabled="index === 0" :aria-label="`上移${card.display_name}`" @click="planner.moveGame(cards, index, -1)"><ArrowUpIcon /></Button><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :disabled="index === cards.length - 1" :aria-label="`下移${card.display_name}`" @click="planner.moveGame(cards, index, 1)"><ArrowDownIcon /></Button></li></ol>
    </div>
  </DialogContent></Dialog>
</template>
