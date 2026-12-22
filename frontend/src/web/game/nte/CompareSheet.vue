<script setup>
import { computed } from 'vue'
import { XIcon } from '@lucide/vue'
import { comparisonGroups } from '../../../nte-roles.js'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Thumb from './Thumb.vue'
import { rolePictures } from './model.js'
/** Two to four characters side by side. A value the source did not give reads 未提供. */
const props = defineProps({ roles: { type: Array, required: true } })
const open = defineModel('open', { type: Boolean })
const emit = defineEmits(['remove'])
const groups = computed(() => comparisonGroups(props.roles))
</script>
<template>
  <Sheet v-model:open="open">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-4xl">
      <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl">角色对比</SheetTitle><SheetDescription>同名的属性或技能按出现的顺序对应。</SheetDescription></SheetHeader>
      <div class="relative min-h-0 flex-1"><div class="peer size-full overflow-auto overscroll-contain outline-none" tabindex="0" role="region" aria-label="角色对比表，可以滚动">
        <table class="w-full" :style="{ minWidth: 6 + roles.length * 7 + 'rem' }"><caption class="sr-only">所选角色的基础、弧盘、属性、战技和城区技能</caption>
          <thead><tr><th scope="col" class="bg-popover sticky top-0 left-0 z-20 w-24 border-b px-3 text-left sm:w-40 sm:px-5"><span class="sr-only">项目</span></th><th v-for="role in roles" :key="role.id || role.name" scope="col" class="bg-popover sticky top-0 z-10 border-b px-2 py-2.5 text-left align-top font-medium"><span class="flex items-start justify-between gap-1"><span class="flex min-w-0 flex-col gap-1.5"><Thumb :candidates="rolePictures(role)" :name="role.name || ''" /><span class="[overflow-wrap:anywhere]">{{ role.name || '未命名角色' }}</span></span><Button variant="ghost" size="icon-sm" class="pointer-coarse:size-11" :aria-label="`移出对比 ${role.name || '未命名角色'}`" @click="emit('remove', role)"><XIcon /></Button></span></th></tr></thead>
          <tbody v-for="group in groups" :key="group.name">
            <tr><th :colspan="roles.length + 1" scope="colgroup" class="border-b px-3 pt-5 pb-1.5 text-left font-semibold sm:px-5"><span class="sticky left-3">{{ group.name }}</span></th></tr>
            <tr v-for="(row, index) in group.rows" :key="index" class="border-b"><th scope="row" class="bg-popover text-muted-foreground sticky left-0 px-3 py-2 text-left font-normal sm:px-5">{{ row.name }}</th><td v-for="(value, place) in row.values" :key="place" class="px-2 py-2 [overflow-wrap:anywhere]" :class="value === '未提供' ? 'text-muted-foreground' : 'font-medium'">{{ value }}</td></tr>
            <tr v-if="!group.rows.length" class="border-b"><th scope="row" class="text-muted-foreground px-3 py-2 text-left font-normal sm:px-5">数据</th><td v-for="role in roles" :key="role.id || role.name" class="text-muted-foreground px-2 py-2">未提供</td></tr>
          </tbody>
        </table>
      </div><i class="ring-ring/50 pointer-events-none absolute inset-0 z-30 ring-inset peer-focus-visible:ring-3" aria-hidden="true" /></div>
    </SheetContent>
  </Sheet>
</template>
