<script setup>
import { computed, useId, useSlots } from 'vue'
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import Meter from '@/components/Meter.vue'
import Ring from '@/components/Ring.vue'
/**
 * One figure in a ring. The ring is filled only against a limit that is known, and a known minimum carries ≥.
 * `pools` are the choices as { key, label }; a few short ones stand side by side, more of them are a menu.
 * With a button in the slot the panel has no room for the row and uses the menu as well.
 */
const props = defineProps({ game: { type: String, required: true }, title: { type: String, default: '这一轮' }, pools: { type: Array, default: () => [] }, pool: String, count: Number, least: Boolean, caption: { type: String, required: true }, cap: Number, figures: { type: Array, default: () => [] }, note: String })
defineEmits(['update:pool'])
const id = useId(), slots = useSlots(), tray = computed(() => !slots.default && props.pools.length < 4 && props.pools.every(row => row.label.length < 5))
const max = computed(() => props.cap > props.count ? props.cap : null)
</script>
<template>
  <section class="panel flex min-w-0 flex-col items-center gap-4 px-4 pt-5 pb-5 md:px-6 md:pb-6" :aria-labelledby="id">
    <header class="flex min-h-[2.625rem] w-full items-center gap-3"><h2 :id="id" class="title section-title shrink-0 text-xl md:text-[1.375rem]" :class="pools.length > 1 && !tray && 'after:hidden'">{{ title }}</h2>
      <Select v-if="pools.length > 1 && !tray" :model-value="pool" @update:model-value="value => $emit('update:pool', value)"><SelectTrigger class="ml-auto min-w-0 shrink" :aria-label="title + '的卡池'"><SelectValue /></SelectTrigger><SelectContent><SelectGroup><SelectItem v-for="row in pools" :key="row.key" :value="row.key">{{ row.label }}</SelectItem></SelectGroup></SelectContent></Select>
    </header>
    <ToggleGroup v-if="pools.length > 1 && tray" type="single" :model-value="pool" class="flex w-full" :aria-label="title + '的卡池'" @update:model-value="value => value && $emit('update:pool', value)"><ToggleGroupItem v-for="row in pools" :key="row.key" :value="row.key" class="flex-1 px-1.5">{{ row.label }}</ToggleGroupItem></ToggleGroup>
    <div class="flex w-full flex-1 flex-col items-center justify-center gap-4">
      <Ring :value="count" :max="max" :size="192" :stroke="9" :class="game === 'endfield' && '[&_circle]:[stroke-linecap:butt]'"><b class="num text-[4.75rem] leading-[0.9]" :class="count == null && 'text-muted-foreground text-[2.5rem]'"><span v-if="least" class="text-[0.6em]">≥</span>{{ count ?? '未知' }}</b><span class="text-muted-foreground mt-1.5 text-[13.5px]">{{ caption }}</span></Ring>
      <p class="sr-only">{{ count == null ? '抽数未知' : `${least ? '≥' : ''}${count} ${caption}` }}</p>
      <div v-if="max" class="w-full"><Meter :value="count" :max="max" :game="game" :class="game === 'endfield' && 'rounded-none [&>span]:rounded-none'" label="离保底上限" /><p class="text-muted-foreground mt-1.5 text-right text-[12.5px]">保底上限 {{ max }} 抽</p></div>
    </div>
    <dl v-if="figures.length" class="grid w-full grid-cols-2 gap-2.5"><div v-for="[label, value, unit] in figures" :key="label" class="bg-muted min-w-0 rounded-md border px-3.5 py-3" :class="figures.length === 1 && 'col-span-2'"><dt class="text-muted-foreground text-[12.5px]">{{ label }}</dt><dd class="mt-1 truncate" :class="unit ? 'num text-[2rem] leading-[1.1]' : 'title text-lg leading-[2.2rem]'" :title="unit ? undefined : value">{{ value }}<small v-if="unit" class="text-muted-foreground ml-1 font-sans text-[13.5px] font-normal">{{ unit }}</small></dd></div></dl>
    <p v-if="note" class="text-muted-foreground bg-foreground/4 w-full rounded-md border px-3 py-2.5 text-[13px] leading-normal">{{ note }}</p>
    <div v-if="$slots.default" class="flex w-full flex-col gap-2"><slot /></div>
  </section>
</template>
