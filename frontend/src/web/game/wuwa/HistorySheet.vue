<script setup>
import { ref, watch } from 'vue'
import { stamp } from '../../../wuwa-display.js'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import TrendLine from '@/components/TrendLine.vue'
import FieldTree from './FieldTree.vue'
import RoleDetail from './RoleDetail.vue'
import TowerFloors from './TowerFloors.vue'
import { signed } from './history.js'
/** One record of the archive: what changed since the one before, and the whole record as it was read. */
const props = defineProps({ row: Object, kind: { type: String, required: true }, names: Object, scopeKey: { type: String, default: '' } })
const emit = defineEmits(['close']), shown = ref(null), shownKind = ref('')
watch(() => props.row, row => { if (row) { shown.value = row; shownKind.value = props.kind } })
</script>
<template>
  <Sheet :open="!!row" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-2xl">
      <template v-if="shown">
        <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="title text-xl">{{ shown.title }}</SheetTitle><SheetDescription>北京时间 {{ stamp(shown.item.observed_at) }} 记录，{{ shown.first ? '是这一项的第一条记录' : '和上一条记录比较' }}</SheetDescription></SheetHeader>
        <div class="line-wuthering_waves flex flex-1 flex-col gap-7 overflow-y-auto overscroll-contain px-5 py-5" tabindex="0" role="region" aria-label="记录内容">
          <section v-if="shown.trend"><h3 class="mb-2 font-semibold">等级变化</h3><TrendLine :points="shown.trend" :label="`${shown.title}的等级`" unit=" 级" :digits="0" :height="96" /></section>
          <section v-if="shown.changes.plain.length"><h3 class="font-semibold">数值变化</h3><table class="w-full text-left"><thead class="text-muted-foreground text-[13px]"><tr class="border-b"><th scope="col" class="py-2 font-normal">项目</th><th scope="col" class="text-right font-normal">之前</th><th scope="col" class="text-right font-normal">之后</th><th scope="col" class="w-20 text-right font-normal">变化</th></tr></thead><tbody><tr v-for="change in shown.changes.plain" :key="change.key" class="border-b"><th scope="row" class="py-2 pr-2 font-normal [overflow-wrap:anywhere]">{{ change.label }}</th><td class="text-right">{{ change.before }}</td><td class="text-right font-medium">{{ change.after }}</td><td class="text-right">{{ change.change }}</td></tr></tbody></table></section>
          <section v-for="change in shown.changes.nested" :key="change.key"><h3 class="font-semibold">{{ change.label }}<span v-if="change.delta != null" class="text-muted-foreground ml-2 text-[13px] font-normal">变化量 {{ signed(change.delta) }}</span></h3><div class="mt-1 grid gap-x-8 gap-y-3 sm:grid-cols-2"><div v-for="[label, value] in [['之前', change.before], ['之后', change.after]]" :key="label"><h4 class="text-muted-foreground text-[13px]">{{ label }}</h4><FieldTree :data="value" /></div></div></section>
          <section><h3 class="mb-2 font-semibold">这次记录的全部内容</h3><TowerFloors v-if="shownKind === 'tower'" :data="shown.item.payload" :names="names" /><RoleDetail v-else-if="shownKind === 'role_detail'" :data="shown.item.payload?.data || shown.item.payload || {}" :scope-key="scopeKey" /><FieldTree v-else :data="shown.item.payload" /></section>
        </div>
      </template>
    </SheetContent>
  </Sheet>
</template>
