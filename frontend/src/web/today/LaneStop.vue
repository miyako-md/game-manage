<script setup>
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { stopText } from './model.js'
/** One place on a game's line: a single item is chosen at once, several open a list. `name` says whose dot it is when the slot has no words. */
defineProps({ rows: { type: Array, required: true }, now: { type: Number, required: true }, name: String })
defineEmits(['pick'])
defineOptions({ inheritAttrs: false })
</script>
<template>
  <DropdownMenu v-if="rows.length > 1">
    <DropdownMenuTrigger as-child><button v-bind="$attrs" type="button" :aria-label="name && `${name}，这里有 ${rows.length} 项，展开`"><slot /></button></DropdownMenuTrigger>
    <DropdownMenuContent class="w-auto max-w-[min(24rem,90vw)]"><DropdownMenuGroup><DropdownMenuItem v-for="row in rows" :key="row.id" class="pointer-coarse:min-h-11" @select="$emit('pick', row)">{{ stopText(row, now) }}</DropdownMenuItem></DropdownMenuGroup></DropdownMenuContent>
  </DropdownMenu>
  <Tooltip v-else>
    <TooltipTrigger as-child><button v-bind="$attrs" type="button" :aria-label="name && `${name}，${stopText(rows[0], now)}`" @click="$emit('pick', rows[0])"><slot /></button></TooltipTrigger>
    <TooltipContent>{{ stopText(rows[0], now) }}</TooltipContent>
  </Tooltip>
</template>
