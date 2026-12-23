<script setup>
import { computed, nextTick, ref } from 'vue'
import { CheckIcon, ChevronDownIcon, PlusIcon, Trash2Icon } from '@lucide/vue'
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
import { KINDS, folded, timeOf } from './model.js'
import AddTask from './AddTask.vue'

/** What is due now and within a day. Everything later, and what is finished, is one press away and counted. */
const props = defineProps({ rows: { type: Array, required: true }, now: { type: Number, required: true }, loading: Boolean, canAdd: Boolean })
const { planner, openEvent } = useWorkspace()
const kind = ref('全部'), adding = ref(false), flash = ref(''), opened = ref([])
const parts = computed(() => folded(props.rows.filter(row => kind.value === '全部' || row.kind === kind.value)))
const shown = computed(() => [...parts.value.near, ...parts.value.later.filter(entry => opened.value.includes(entry.group))])
const toggle = group => { opened.value = opened.value.includes(group) ? opened.value.filter(other => other !== group) : [...opened.value, group] }
async function remove(task) {
  if (await confirm({ title: `删除待办“${task.name}”？`, text: '只从这个浏览器中删除，不能恢复。', action: '删除' })) planner.removeTask(task.id)
}
/** Brings one row into view and hands it the focus; the map calls this. */
async function jump(id) {
  kind.value = '全部'; flash.value = ''
  await nextTick()
  const hidden = parts.value.later.find(entry => entry.rows.some(row => row.id === id))
  if (hidden && !opened.value.includes(hidden.group)) toggle(hidden.group)
  flash.value = id; await nextTick()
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
      <div class="flex flex-wrap items-center gap-2 md:pointer-coarse:-mt-3 md:pointer-coarse:-mb-1">
        <ToggleGroup :model-value="kind" type="single" variant="outline" size="sm" aria-label="按类型筛选" @update:model-value="value => { if (value) kind = value }"><ToggleGroupItem v-for="item in ['全部', ...KINDS]" :key="item" :value="item" class="min-h-7 px-2.5">{{ item }}</ToggleGroupItem></ToggleGroup>
        <Button v-if="canAdd" size="sm" variant="outline" @click="adding = true"><PlusIcon data-icon="inline-start" />待办</Button>
      </div>
    </template>
    <p v-if="!parts.near.length" class="text-muted-foreground py-2.5">{{ loading ? '正在读取' : kind === '全部' ? '24 小时内没有要做的事。' : `24 小时内没有${kind}类的项目。` }}</p>
    <section v-for="entry in shown" :key="entry.group" :aria-label="entry.label" class="mt-2 first:mt-0">
      <h3 class="text-muted-foreground flex justify-between border-b pb-1 text-[13px] font-medium" :class="entry.group === 'now' && 'text-now'"><span>{{ entry.label }}</span><span>{{ entry.rows.length }} 项</span></h3>
      <ul>
        <li v-for="row in entry.rows" :id="'row-' + row.id" :key="row.id" tabindex="-1" :class="[row.game && 'line-' + row.game, flash === row.id && 'flash-row']" class="focus-visible:outline-ring grid min-h-11 grid-cols-[5rem_1.5rem_minmax(0,1fr)_auto] items-center gap-x-3 border-b py-1 md:grid-cols-[10.5rem_1.5rem_minmax(0,1fr)_9rem_auto]">
          <p class="items-baseline gap-2 md:flex" :class="row.done && 'opacity-60'"><b class="num text-lg leading-tight" :class="row.group === 'now' ? 'text-now' : row.at == null && 'text-muted-foreground font-sans text-[13px] font-normal'">{{ timeOf(row, now)[0] }}</b><span v-if="timeOf(row, now)[1]" class="text-muted-foreground block text-xs leading-tight md:text-[13px]">{{ timeOf(row, now)[1] }}</span></p>
          <LineBadge :game="row.game" size="sm" />
          <p class="min-w-0 [overflow-wrap:anywhere] md:flex md:items-baseline md:gap-2.5" :class="[row.done && 'text-muted-foreground', !row.total && 'md:col-span-2']">
            <button v-if="row.event" type="button" class="focus-visible:ring-ring/50 rounded-sm text-left font-medium underline-offset-4 outline-none hover:underline focus-visible:ring-3 md:line-clamp-2 max-md:relative max-md:after:absolute max-md:after:inset-x-0 max-md:after:-inset-y-[11px]" @click="openEvent(row.event)">{{ row.title }}</button>
            <span v-else class="font-medium">{{ row.title }}</span>
            <span class="text-muted-foreground text-[13px] max-md:block md:shrink-0">{{ [row.game ? gameOf(row.game).display_name : '我的待办', row.detail].filter(Boolean).join('，') }}<Badge v-if="row.estimated" variant="outline" class="ml-1.5 border-dashed">预计</Badge></span>
          </p>
          <div v-if="row.total" class="hidden items-center gap-2.5 md:flex"><Meter :value="row.current" :max="row.total" :game="row.game" :label="row.title" /><span class="num text-muted-foreground shrink-0 text-sm">{{ row.current }}/{{ row.total }}</span></div>
          <div class="flex items-center justify-end md:min-w-14">
            <template v-if="row.task"><label class="flex min-h-9 cursor-pointer items-center gap-2 pl-2 pointer-coarse:min-h-11"><Checkbox :model-value="row.done" :aria-label="`完成 ${row.title}`" @update:model-value="planner.toggleTask(row.task, now)" /><span aria-hidden="true">完成</span></label><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :aria-label="`删除待办 ${row.title}`" @click="remove(row.task)"><Trash2Icon /></Button></template>
            <span v-else-if="row.done" class="text-ok flex items-center gap-1 text-[13px] font-medium"><CheckIcon class="size-4" aria-hidden="true" />已完成</span>
            <span v-else-if="row.total" class="num text-sm md:hidden">{{ row.current }}/{{ row.total }}</span>
            <Button v-else-if="row.event" variant="ghost" size="sm" class="h-8 px-2.5" :aria-label="`${row.title}的详情`" @click="openEvent(row.event)">详情</Button>
          </div>
        </li>
      </ul>
    </section>
    <div v-if="parts.later.length" class="-mx-2 -mb-1.5 flex flex-wrap items-center gap-x-1 pt-1.5"><Button v-for="entry in parts.later" :key="entry.group" variant="ghost" size="sm" class="text-muted-foreground h-8 px-2 font-medium" :aria-expanded="opened.includes(entry.group)" @click="toggle(entry.group)">{{ entry.label }} {{ entry.rows.length }} 项<ChevronDownIcon data-icon="inline-end" class="transition-transform" :class="opened.includes(entry.group) && 'rotate-180'" /></Button></div>
    <AddTask v-model:open="adding" />
  </Block>
</template>
