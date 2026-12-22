<script setup>
import { computed, shallowRef, watch } from 'vue'
import { percentOf } from '../../../dashboard.js'
import { nteAssetImage } from '../../../nte-artwork.js'
import { vehicleDecorationType } from '../../../nte-display.js'
import { Badge } from '@/components/ui/badge'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Meter from '@/components/Meter.vue'
import Picture from '@/components/Picture.vue'
import Thumb from './Thumb.vue'
import { list, ownedText, residentsOf, show, statText } from './model.js'
/** One house or vehicle in full. Values stay as the source writes them, without a unit it did not give. */
const props = defineProps({ cap: { type: String, required: true }, entry: Object, roles: { type: Array, required: true } })
const emit = defineEmits(['close'])
const shown = shallowRef(null)
watch(() => props.entry, entry => { if (entry) shown.value = entry }, { immediate: true })
const residents = computed(() => residentsOf(shown.value, props.roles))
const PARTS = { realestate: ['入住角色', '家具'], vehicles: ['基础属性', '进阶属性', '装饰与涂装'] }
</script>
<template>
  <Sheet :open="!!entry" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md">
      <template v-if="shown">
        <SheetHeader class="border-b px-5 py-4 pr-12"><SheetTitle class="text-xl leading-snug [overflow-wrap:anywhere]">{{ shown.name || `未命名${cap === 'vehicles' ? '载具' : '房产'}` }}</SheetTitle><SheetDescription>{{ ownedText(shown.owned) }}</SheetDescription></SheetHeader>
        <div class="line-nte flex flex-1 flex-col gap-6 overflow-y-auto overscroll-contain px-5 py-5">
          <Picture :candidates="[nteAssetImage(cap, shown.id)]" class="bg-muted aspect-video w-full rounded-md object-contain" />
          <template v-if="cap === 'realestate'">
            <section :aria-label="PARTS.realestate[0]"><h3 class="pb-1 font-semibold">入住角色</h3><ul v-if="residents.length" class="border-t"><li v-for="row in residents" :key="row.id" class="flex items-center gap-3 border-b py-2"><Thumb :candidates="row.pictures" :name="row.name" class="size-9" />{{ row.name }}</li></ul><p v-else class="text-muted-foreground border-y py-3">没有提供入住角色。</p></section>
            <section :aria-label="PARTS.realestate[1]"><h3 class="pb-1 font-semibold">家具</h3><ul v-if="list(shown.furniture).length" class="border-t"><li v-for="(item, index) in list(shown.furniture)" :key="index" class="flex justify-between gap-3 border-b py-2"><span class="[overflow-wrap:anywhere]">{{ item.name || `家具 ${item.id}` }}</span><span class="shrink-0" :class="item.owned === true ? 'font-medium' : 'text-muted-foreground'">{{ ownedText(item.owned) }}</span></li></ul><p v-else class="text-muted-foreground border-y py-3">没有提供家具明细。</p></section>
          </template>
          <template v-else>
            <section :aria-label="PARTS.vehicles[0]"><h3 class="pb-1 font-semibold">基础属性</h3><dl v-if="list(shown.base).length" class="border-t"><div v-for="(stat, index) in list(shown.base)" :key="index" class="flex justify-between gap-3 border-b py-2"><dt class="text-muted-foreground">{{ stat.name || '未命名属性' }}</dt><dd class="font-medium" :title="`来源的原始值：${stat.value ?? '未提供'}`">{{ statText(stat) }}</dd></div></dl><p v-else class="text-muted-foreground border-y py-3">没有提供基础属性。</p></section>
            <section :aria-label="PARTS.vehicles[1]"><h3 class="pb-1 font-semibold">进阶属性</h3><dl v-if="list(shown.advanced).length" class="border-t"><div v-for="(stat, index) in list(shown.advanced)" :key="index" class="border-b py-2"><div class="flex justify-between gap-3"><dt class="text-muted-foreground">{{ stat.name || '未命名属性' }}</dt><dd :title="`来源的原始值：${stat.value ?? '未提供'}`"><b class="font-medium">{{ statText(stat) }}</b><span class="text-muted-foreground"> / {{ show(stat.maximum) }}</span></dd></div><Meter v-if="percentOf(stat.value, stat.maximum) != null" class="mt-1.5" game="nte" :label="stat.name || '未命名属性'" :value="stat.value" :max="stat.maximum" /></div></dl><p v-else class="text-muted-foreground border-y py-3">没有提供进阶属性。</p></section>
            <section :aria-label="PARTS.vehicles[2]"><h3 class="pb-1 font-semibold">装饰与涂装</h3><ul v-if="list(shown.models).length" class="flex flex-wrap gap-1.5 border-y py-3"><li v-for="(model, index) in list(shown.models)" :key="index"><Badge variant="secondary">{{ vehicleDecorationType(model.type) }}</Badge></li></ul><p v-else class="text-muted-foreground border-y py-3">没有提供装饰和涂装。</p></section>
          </template>
        </div>
      </template>
    </SheetContent>
  </Sheet>
</template>
