<script setup>
import { computed, shallowRef, watch } from 'vue'
import { HouseIcon } from '@lucide/vue'
import { percentOf } from '../../../dashboard.js'
import { nteAssetImage } from '../../../nte-artwork.js'
import { vehicleDecorationType } from '../../../nte-display.js'
import { Badge } from '@/components/ui/badge'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import Meter from '@/components/Meter.vue'
import Picture from '@/components/Picture.vue'
import CarPicture from './CarPicture.vue'
import Thumb from './Thumb.vue'
import { furnitureOf, isShown } from './assets.js'
import { list, ownedText, residentsOf, show, statText } from './model.js'
/** One house or vehicle in full. Values stay as the source writes them, without a unit it did not give. */
const props = defineProps({ cap: { type: String, required: true }, entry: Object, roles: { type: Array, required: true }, showId: [String, Number] })
const emit = defineEmits(['close'])
const shown = shallowRef(null)
watch(() => props.entry, entry => { if (entry) shown.value = entry }, { immediate: true })
const residents = computed(() => residentsOf(shown.value, props.roles)), furniture = computed(() => furnitureOf(shown.value))
</script>
<template>
  <Sheet :open="!!entry" @update:open="open => { if (!open) emit('close') }">
    <SheetContent class="line-nte gap-0 data-[side=right]:w-full data-[side=right]:sm:max-w-md [&>[data-slot=sheet-close]]:bg-black/60 [&>[data-slot=sheet-close]]:text-white">
      <div v-if="shown" class="focus-visible:ring-ring/50 flex-1 overflow-y-auto overscroll-contain outline-none focus-visible:ring-3 focus-visible:ring-inset" tabindex="0" role="region" :aria-label="`${cap === 'vehicles' ? '载具' : '房产'}资料`">
        <CarPicture v-if="cap === 'vehicles'" :entry="shown" class="aspect-[1.9] w-full" />
        <div v-else class="bg-muted text-muted-foreground relative flex aspect-[1.6] w-full items-center justify-center"><Picture :candidates="[nteAssetImage(cap, shown.id)]" class="absolute inset-0 size-full object-cover"><HouseIcon class="size-12 opacity-40" aria-hidden="true" /></Picture></div>
        <SheetHeader class="border-t-2 border-t-(--line) px-5 pt-4 pb-1"><SheetTitle class="title text-2xl leading-snug [overflow-wrap:anywhere]">{{ shown.name || `未命名${cap === 'vehicles' ? '载具' : '房产'}` }}</SheetTitle><SheetDescription>{{ cap === 'vehicles' && isShown(shown, showId) ? '展示中' : ownedText(shown.owned) }}</SheetDescription></SheetHeader>
        <div class="flex flex-col gap-6 px-5 pt-3 pb-8">
          <template v-if="cap === 'realestate'">
            <section aria-label="入住角色"><h3 class="pb-2 font-semibold">入住角色</h3><ul v-if="residents.length" class="grid grid-cols-2 gap-2"><li v-for="row in residents" :key="row.id" class="bg-muted flex items-center gap-2.5 rounded-md p-1.5 pr-3"><Thumb :candidates="row.pictures" :name="row.name" class="size-10" /><span class="min-w-0 font-medium [overflow-wrap:anywhere]">{{ row.name }}</span></li></ul><p v-else class="text-muted-foreground">没有提供入住角色。</p></section>
            <section aria-label="家具"><h3 class="flex justify-between gap-3 pb-1 font-semibold">家具<span v-if="furniture" class="text-muted-foreground font-normal">{{ furniture.text.replace('家具 ', '') }}</span></h3><Meter v-if="furniture" class="mb-1" game="nte" label="已有的家具" :value="furniture.have" :max="furniture.total" /><ul v-if="furniture"><li v-for="(item, index) in list(shown.furniture)" :key="index" class="flex justify-between gap-3 border-b py-2 last:border-b-0"><span class="[overflow-wrap:anywhere]">{{ item.name || `家具 ${item.id}` }}</span><span class="shrink-0" :class="item.owned === true ? 'font-medium' : 'text-muted-foreground'">{{ ownedText(item.owned) }}</span></li></ul><p v-else class="text-muted-foreground">没有提供家具明细。</p></section>
          </template>
          <template v-else>
            <section aria-label="基础属性"><h3 class="pb-2 font-semibold">基础属性</h3><dl v-if="list(shown.base).length" class="grid grid-cols-2 gap-2 sm:grid-cols-3"><div v-for="(stat, index) in list(shown.base)" :key="index" class="bg-muted rounded-md px-3 py-2"><dt class="text-muted-foreground text-[13px]">{{ stat.name || '未命名属性' }}</dt><dd class="[overflow-wrap:anywhere]" :class="/^\d/.test(statText(stat)) ? 'num text-xl' : 'leading-7'" :title="`来源的原始值：${stat.value ?? '未提供'}`">{{ statText(stat) }}</dd></div></dl><p v-else class="text-muted-foreground">没有提供基础属性。</p></section>
            <section aria-label="进阶属性"><h3 class="pb-1 font-semibold">进阶属性</h3><dl v-if="list(shown.advanced).length"><div v-for="(stat, index) in list(shown.advanced)" :key="index" class="border-b py-2.5 last:border-b-0"><div class="flex justify-between gap-3"><dt class="text-muted-foreground">{{ stat.name || '未命名属性' }}</dt><dd :title="`来源的原始值：${stat.value ?? '未提供'}`"><b class="font-medium">{{ statText(stat) }}</b><span class="text-muted-foreground"> / {{ show(stat.maximum) }}</span></dd></div><Meter v-if="percentOf(stat.value, stat.maximum) != null" class="mt-1.5" game="nte" :label="stat.name || '未命名属性'" :value="stat.value" :max="stat.maximum" /></div></dl><p v-else class="text-muted-foreground">没有提供进阶属性。</p></section>
            <section aria-label="装饰与涂装"><h3 class="pb-2 font-semibold">装饰与涂装</h3><ul v-if="list(shown.models).length" class="flex flex-wrap gap-1.5"><li v-for="(model, index) in list(shown.models)" :key="index"><Badge variant="secondary">{{ vehicleDecorationType(model.type) }}</Badge></li></ul><p v-else class="text-muted-foreground">没有提供装饰和涂装。</p></section>
          </template>
        </div>
      </div>
    </SheetContent>
  </Sheet>
</template>
