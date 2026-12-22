<script setup>
import { computed, defineAsyncComponent, ref, watch } from 'vue'
import { getSklandOperator } from '../../../endfield-tools-api.js'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import Notice from '@/components/Notice.vue'
import Loadout from './Loadout.vue'
import { nameOf, shown, timeOf } from './profile.js'
import { readable, useRequest } from './requests.js'

/** One operator with equipment and skills, read when opened. The profile's own time is never used for it. */
const props = defineProps({ operator: { type: Object, default: null }, operators: { type: Array, default: () => [] } })
const emit = defineEmits(['close'])
const OperatorGuide = defineAsyncComponent(() => import('./OperatorGuide.vue'))
const { data, busy, error, load, reset } = useRequest((signal, id) => getSklandOperator(id, signal))
const shownOperator = ref(null), guideOpen = ref(false)
watch(() => props.operator?.id, id => {
  // A closed sheet keeps its text while it slides out; an answer still on its way is dropped.
  reset(); guideOpen.value = false
  if (id) { shownOperator.value = props.operator; load(id) }
})
const detail = computed(() => data.value?.operator || data.value?.payload || null)
const problem = computed(() => error.value || readable(data.value?.error) || (data.value && !detail.value && !busy.value ? '暂时无法读取这名干员的配装。' : ''))
const name = computed(() => detail.value?.name || shownOperator.value?.name || '干员')
// The opened operator is the only one whose weapon is known, so it alone can be compared with a guide.
const roster = computed(() => detail.value?.weapon ? props.operators.map(role => role.id === shownOperator.value.id ? { ...role, weapon: detail.value.weapon } : role) : props.operators)
</script>
<template>
  <Sheet :open="!!operator" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="line-endfield gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-xl">
      <template v-if="shownOperator">
        <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl [overflow-wrap:anywhere]">{{ name }}</SheetTitle><SheetDescription>{{ [shownOperator.rarity == null ? '稀有度未知' : `${shownOperator.rarity}★`, nameOf(shownOperator.profession), nameOf(shownOperator.property), `${shown(shownOperator.level)} 级`].join(' · ') }}</SheetDescription></SheetHeader>
        <div class="flex flex-1 flex-col gap-6 focus-visible:ring-ring/50 overflow-y-auto overscroll-contain px-5 py-5 outline-none focus-visible:ring-3 focus-visible:ring-inset" tabindex="0" role="region" aria-label="干员配装">
          <div class="flex flex-wrap items-center gap-x-3 gap-y-2"><p class="text-muted-foreground min-w-0 flex-1 text-[13px]">{{ busy ? '正在读取配装' : detail ? `配装同步于 ${timeOf(data.fetched_at)}${data.stale ? '，正在显示上次读取的配装' : data.fetched_at ? '' : '，来源没有提供单独的时间'}` : '' }}</p><Button size="sm" variant="outline" :disabled="busy" @click="load(shownOperator.id)">重新读取配装</Button></div>
          <Notice v-if="problem" :title="detail ? '配装没有更新' : '配装读取失败'">{{ problem }}</Notice>
          <p v-if="busy && !detail" role="status" class="flex items-center gap-2 py-6"><Spinner />正在读取配装</p>
          <Loadout v-if="detail" :operator="detail" />
          <section class="border-foreground border-t-2 pt-3"><div class="flex items-center justify-between gap-3"><h3 class="font-semibold">培养攻略</h3><Button size="sm" variant="outline" :aria-expanded="guideOpen" @click="guideOpen = !guideOpen">{{ guideOpen ? '收起攻略' : '查看攻略' }}</Button></div><OperatorGuide v-if="guideOpen" class="mt-3" :name="name" :operators="roster" /></section>
        </div>
      </template>
    </SheetContent>
  </Sheet>
</template>
