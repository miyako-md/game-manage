<script setup>
import { computed, nextTick, ref } from 'vue'
import { CheckIcon, PlusIcon, Trash2Icon } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Block from '@/components/Block.vue'
import LineBadge from '@/components/LineBadge.vue'
import Meter from '@/components/Meter.vue'
import { confirm } from '@/app/confirm.js'
import { gameOf } from '@/app/games.js'
import { useWorkspace } from '@/app/workspace.js'
import { KINDS, grouped, timeOf } from './model.js'
import AddTask from './AddTask.vue'

const props = defineProps({ rows: { type: Array, required: true }, now: { type: Number, required: true }, loading: Boolean, canAdd: Boolean })
const { planner, openEvent } = useWorkspace()
const LIMITS = { week: 12, later: 8 }
const kind = ref('全部'), adding = ref(false), flash = ref(''), expanded = ref([])
const groups = computed(() => grouped(props.rows.filter(row => kind.value === '全部' || row.kind === kind.value)).map(entry => {
  const limit = expanded.value.includes(entry.group) ? Infinity : LIMITS[entry.group] ?? Infinity, hidden = Math.max(0, entry.rows.length - limit)
  return { ...entry, hidden, open: entry.rows.filter(row => !row.done).length, shown: entry.rows.slice(0, limit) }
}))
async function remove(task) {
  if (await confirm({ title: `删除待办“${task.name}”？`, text: '只从这个浏览器中删除，不能恢复。', action: '删除' })) planner.removeTask(task.id)
}
/** Brings one row into view and hands it the focus; the map calls this. */
async function jump(id) {
  kind.value = '全部'; expanded.value = Object.keys(LIMITS); flash.value = ''
  await nextTick(); flash.value = id; await nextTick()
  const row = document.getElementById('row-' + id)
  row?.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
  // A closing menu returns the focus to its button first.
  setTimeout(() => row?.focus({ preventScroll: true }), 50)
}
defineExpose({ jump })
</script>
<template>
  <Block title="时刻表" note="北京时间">
    <template #actions>
      <div class="flex flex-wrap items-center gap-2">
        <ToggleGroup :model-value="kind" type="single" variant="outline" size="sm" aria-label="按类型筛选" @update:model-value="value => { if (value) kind = value }"><ToggleGroupItem v-for="item in ['全部', ...KINDS]" :key="item" :value="item" class="px-2.5">{{ item }}</ToggleGroupItem></ToggleGroup>
        <Button v-if="canAdd" size="sm" variant="outline" @click="adding = true"><PlusIcon data-icon="inline-start" />待办</Button>
      </div>
    </template>
    <p v-if="!groups.length" class="text-muted-foreground border-b py-6">{{ loading ? '正在读取' : kind === '全部' ? '现在没有要做的事。' : `没有${kind}类的项目。` }}</p>
    <div v-for="entry in groups" :key="entry.group" class="mt-2 first:mt-0">
      <h3 class="bg-background text-muted-foreground sticky top-14 z-10 flex justify-between border-b py-1.5 text-[13px] font-medium" :class="entry.group === 'now' && 'text-now'"><span>{{ entry.label }}</span><span>{{ entry.open }} 项</span></h3>
      <ul>
        <li v-for="row in entry.shown" :id="'row-' + row.id" :key="row.id" tabindex="-1" :class="[row.game && 'line-' + row.game, flash === row.id && 'flash-row']" class="focus-visible:outline-ring grid min-h-14 grid-cols-[4.25rem_1.5rem_minmax(0,1fr)_auto] items-center gap-x-3 border-b py-2 sm:grid-cols-[6rem_1.5rem_minmax(0,1fr)_9rem_6rem]">
          <div :class="row.done && 'opacity-60'"><p class="leading-tight" :class="[row.at == null && row.group !== 'now' ? 'text-muted-foreground' : 'text-lg font-medium', row.group === 'now' && 'text-now']">{{ timeOf(row, now)[0] }}</p><p v-if="timeOf(row, now)[1]" class="text-muted-foreground text-xs">{{ timeOf(row, now)[1] }}</p></div>
          <LineBadge :game="row.game" />
          <div class="min-w-0 [overflow-wrap:anywhere]" :class="row.done && 'text-muted-foreground'">
            <button v-if="row.event" type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none hover:underline focus-visible:ring-3" @click="openEvent(row.event)">{{ row.title }}</button>
            <p v-else class="font-medium">{{ row.title }}</p>
            <p class="text-muted-foreground text-[13px]">{{ [row.game ? gameOf(row.game).display_name : '我的待办', row.detail].filter(Boolean).join(' · ') }}<Badge v-if="row.estimated" variant="outline" class="ml-1.5 border-dashed">预计</Badge></p>
          </div>
          <div class="hidden sm:block"><template v-if="row.total"><p class="mb-1 text-right text-[13px]">{{ row.current }} / {{ row.total }}</p><Meter :value="row.current" :max="row.total" :game="row.game" :label="row.title" /></template></div>
          <div class="flex items-center justify-end">
            <template v-if="row.task"><label class="flex min-h-11 cursor-pointer items-center gap-2 pl-2"><Checkbox :model-value="row.done" :aria-label="`完成 ${row.title}`" @update:model-value="planner.toggleTask(row.task, now)" /><span aria-hidden="true">完成</span></label><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :aria-label="`删除待办 ${row.title}`" @click="remove(row.task)"><Trash2Icon /></Button></template>
            <span v-else-if="row.done" class="text-ok flex items-center gap-1 text-[13px] font-medium"><CheckIcon class="size-4" aria-hidden="true" />已完成</span>
            <span v-else-if="row.total" class="text-[13px] sm:hidden">{{ row.current }}/{{ row.total }}</span>
            <Button v-else-if="row.event" variant="ghost" size="sm" :aria-label="`${row.title}的详情`" @click="openEvent(row.event)">详情</Button>
          </div>
        </li>
      </ul>
      <Button v-if="entry.hidden" variant="ghost" size="sm" class="mt-1" @click="expanded.push(entry.group)">再显示 {{ entry.hidden }} 项</Button>
    </div>
    <AddTask v-model:open="adding" />
  </Block>
</template>
