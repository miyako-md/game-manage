<script setup>
import { computed, ref } from 'vue'
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import { useWorkspace } from '@/app/workspace.js'
import { deadlineDays } from './model.js'

const props = defineProps({ events: { type: Array, required: true }, now: { type: Number, required: true }, loading: Boolean })
const { openEvent } = useWorkspace()
const range = ref('7')
const days = computed(() => deadlineDays(props.events, props.now, Number(range.value)))
const total = computed(() => days.value.reduce((sum, day) => sum + day.rows.length, 0)), peak = computed(() => Math.max(3, ...days.value.map(day => day.rows.length)))
const height = count => count / peak.value * 68 + '%'
const HATCH = '[background:repeating-linear-gradient(135deg,var(--foreground)_0_1.5px,transparent_1.5px_5px)]'
</script>
<template>
  <Block title="截止分布" :note="total ? `${range} 天内 ${total} 项` : ''">
    <template #actions><Tabs v-model="range" class="pointer-coarse:-mt-3 pointer-coarse:-mb-1"><TabsList aria-label="截止分布的范围"><TabsTrigger value="7" class="min-h-7">7 天</TabsTrigger><TabsTrigger value="30" class="min-h-7">30 天</TabsTrigger></TabsList></Tabs></template>
    <p v-if="!total" class="text-muted-foreground">{{ loading ? '正在读取' : `未来 ${range} 天没有活动截止。` }}</p>
    <template v-else>
      <ol class="flex h-[4.5rem] items-end gap-[2px] border-b" :aria-label="`未来 ${range} 天每天结束的活动数`">
        <li v-for="day in days" :key="day.time" class="flex h-full min-w-0 flex-1 flex-col justify-end">
          <span v-if="!day.rows.length" class="sr-only">{{ day.text }}</span>
          <DropdownMenu v-else>
            <DropdownMenuTrigger as-child><button type="button" class="hover:bg-muted focus-visible:ring-ring/50 flex h-full w-full flex-col items-center justify-end rounded-sm outline-none focus-visible:ring-3" :aria-label="day.text + '，展开'"><span v-if="range === '7'" class="num mb-0.5 text-sm leading-none" aria-hidden="true">{{ day.rows.length }}</span><i v-if="day.soft" class="border-foreground block w-full max-w-6 rounded-t-[4px] border" :class="HATCH" :style="{ height: height(day.soft) }" /><i v-if="day.firm" class="bg-foreground block w-full max-w-6" :class="day.soft ? 'mt-[2px]' : 'rounded-t-[4px]'" :style="{ height: height(day.firm) }" /></button></DropdownMenuTrigger>
            <DropdownMenuContent class="w-auto max-w-[min(24rem,90vw)]"><DropdownMenuGroup><DropdownMenuItem v-for="event in day.rows" :key="event.id" @select="openEvent(event)"><LineBadge :game="event.gameId" /><span>{{ event.estimated ? '预计 ' : '' }}{{ event.name }}</span></DropdownMenuItem></DropdownMenuGroup></DropdownMenuContent>
          </DropdownMenu>
        </li>
      </ol>
      <div class="text-muted-foreground mt-1 flex gap-[2px] text-xs" aria-hidden="true"><span v-for="day in days" :key="day.time" class="flex-1 text-center whitespace-nowrap" :class="range === '30' && 'w-0 overflow-visible'">{{ day.label }}</span></div>
      <p v-if="days.some(day => day.soft)" class="text-muted-foreground mt-2 flex items-center gap-1.5 text-xs"><i class="border-foreground inline-block h-2.5 w-4 border" :class="HATCH" />斜纹是推算的截止时间，可能变化</p>
    </template>
  </Block>
</template>
