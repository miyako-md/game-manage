<script setup>
import { computed } from 'vue'
import { XIcon } from '@lucide/vue'
import { comparisonGroups } from '../../../nte-roles.js'
import { Button } from '@/components/ui/button'
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import Thumb from './Thumb.vue'
import { rolePictures } from './model.js'
/** Two to four characters side by side. A value the source did not give reads 未提供. */
const props = defineProps({ roles: { type: Array, required: true } })
const open = defineModel('open', { type: Boolean })
const emit = defineEmits(['remove'])
// The first figures are read first: large, with the highest of them marked unless all are equal.
const FIRST = ['等级', '觉醒', '混频']
const groups = computed(() => comparisonGroups(props.roles).map((group, place) => ({ ...group, rows: group.rows.map(row => {
  const large = !place && FIRST.includes(row.name), known = large ? row.values.filter(Number.isFinite) : [], top = Math.max(...known)
  return { ...row, large, best: known.some(value => value !== top) ? top : null }
}) })))
</script>
<template>
  <Dialog v-model:open="open">
    <!-- It may be asked for in a character's panel, which then stays under it. -->
    <DialogContent :show-close-button="false" class="line-nte bg-card border-input z-55 flex max-h-[calc(100dvh-1.5rem)] w-full max-w-[calc(100%-1.5rem)] flex-col gap-0 overflow-hidden rounded-(--radius) border p-0 text-[15px] shadow-[0_0_0_100vmax_rgb(var(--shade)/0.72)] ring-0 sm:max-w-[min(60rem,calc(100%-2rem))]">
      <header class="border-b px-4.5 py-4 pr-16 md:px-7"><DialogTitle class="title text-2xl">角色对比</DialogTitle><DialogDescription class="text-[13px]">同名的属性或技能按出现的顺序对应。</DialogDescription></header>
      <div class="relative flex min-h-0 flex-1"><div class="peer w-full overflow-auto overscroll-contain outline-none" tabindex="0" role="region" aria-label="角色对比表，可以滚动">
        <table class="w-full table-fixed" :style="{ minWidth: 6 + roles.length * 7 + 'rem' }"><caption class="sr-only">所选角色的基础、弧盘、属性、战技和城区技能</caption>
          <thead><tr><th scope="col" class="bg-card sticky top-0 left-0 z-20 w-24 border-b px-3 text-left sm:w-44 md:px-7"><span class="sr-only">项目</span></th><th v-for="role in roles" :key="role.id || role.name" scope="col" class="bg-card sticky top-0 z-10 border-b px-2 py-3 text-left align-top font-bold"><span class="flex items-start justify-between gap-1"><span class="flex min-w-0 flex-col gap-2 sm:flex-row sm:items-center"><Thumb :candidates="rolePictures(role)" :name="role.name || ''" class="size-12 rounded-full" /><span class="[overflow-wrap:anywhere]">{{ role.name || '未命名角色' }}</span></span><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :aria-label="`移出对比 ${role.name || '未命名角色'}`" @click="emit('remove', role)"><XIcon /></Button></span></th></tr></thead>
          <tbody v-for="group in groups" :key="group.name">
            <tr><th :colspan="roles.length + 1" scope="colgroup" class="text-muted-foreground border-b px-3 pt-5 pb-1.5 text-left text-[13.5px] font-bold md:px-7"><span class="sticky left-3">{{ group.name }}</span></th></tr>
            <tr v-for="(row, index) in group.rows" :key="index" class="border-b"><th scope="row" class="bg-card text-muted-foreground sticky left-0 px-3 py-2.5 text-left font-normal md:px-7">{{ row.name }}</th><td v-for="(value, place) in row.values" :key="place" class="px-2 py-2.5 [overflow-wrap:anywhere]" :class="value === '未提供' ? 'text-muted-foreground' : row.large ? ['num text-[2rem] leading-none', value === row.best ? 'text-(--line-text)' : row.best != null && 'text-muted-foreground'] : 'font-medium'">{{ value }}</td></tr>
            <tr v-if="!group.rows.length" class="border-b"><th scope="row" class="text-muted-foreground px-3 py-2.5 text-left font-normal md:px-7">数据</th><td v-for="role in roles" :key="role.id || role.name" class="text-muted-foreground px-2 py-2.5">未提供</td></tr>
          </tbody>
        </table>
      </div><i class="ring-ring/50 pointer-events-none absolute inset-0 z-30 ring-inset peer-focus-visible:ring-3" aria-hidden="true" /></div>
      <DialogClose as-child><Button variant="outline" size="icon" class="absolute top-3 right-3 z-30"><XIcon /><span class="sr-only">关闭</span></Button></DialogClose>
    </DialogContent>
  </Dialog>
</template>
