<script setup>
import { computed } from 'vue'
import { HouseIcon } from '@lucide/vue'
import { nteAssetImage } from '../../../nte-artwork.js'
import Meter from '@/components/Meter.vue'
import Picture from '@/components/Picture.vue'
import { furnitureOf, ownedFirst } from './assets.js'
import { ownedText, residentsOf } from './model.js'
/** Houses as pictures. With enough of them the ones not owned get a lower row of their own. */
const props = defineProps({ entries: { type: Array, required: true }, roles: { type: Array, required: true } })
defineEmits(['open'])
const rows = computed(() => ownedFirst(props.entries).map((entry, index) => ({ key: `${entry.id}-${index}`, entry, owned: entry.owned === true, residents: residentsOf(entry, props.roles), furniture: furnitureOf(entry) })))
const groups = computed(() => { const owned = rows.value.filter(row => row.owned), rest = rows.value.filter(row => !row.owned); return (owned.length > 2 ? [owned, rest] : [rows.value]).filter(group => group.length) })
const tag = row => row.owned && row.residents.length ? `已入住 ${row.residents.length} 人` : ownedText(row.entry.owned)
</script>
<template>
  <div class="flex flex-col gap-2.5 md:gap-4">
    <ul v-for="(group, number) in groups" :key="number" class="flex flex-wrap gap-2.5 md:gap-4">
      <li v-for="(row, index) in group" :key="row.key" class="flex flex-1 sm:max-w-[calc(50%-0.5rem)] sm:min-w-[15.5rem]" :class="[number ? 'min-w-[calc(50%-0.3125rem)]' : 'min-w-full', !number && !index && 'lg:flex-[1.35]']">
        <button type="button" class="on-art group/house focus-visible:ring-ring/50 relative flex w-full flex-col justify-end overflow-hidden rounded-lg border bg-[rgb(var(--shade))] text-left outline-none hover:border-(--line) focus-visible:ring-3" :class="number ? 'h-44 md:h-52' : 'h-56 md:h-80'" @click="$emit('open', row.entry)">
          <Picture :candidates="[nteAssetImage('realestate', row.entry.id)]" class="absolute inset-0 size-full object-cover transition-transform duration-500 group-hover/house:scale-[1.04]" :class="!row.owned && 'brightness-[0.6] grayscale'"><HouseIcon class="absolute left-1/2 -translate-x-1/2 opacity-25" :class="number ? 'top-6 size-9' : 'top-[22%] size-12'" aria-hidden="true" /></Picture>
          <span class="relative w-full bg-linear-to-t from-[rgb(var(--shade)/0.94)] to-transparent px-4 pb-4 md:px-5 md:pb-5" :class="row.owned ? 'from-36% pt-20' : 'from-20% pt-14'">
            <span class="mb-1.5 inline-block rounded border px-2 py-px text-xs font-semibold" :class="row.owned ? 'border-(--line)/50 bg-(--line)/25 text-[color-mix(in_oklab,var(--line-text)_40%,#fff)]' : 'border-white/25 bg-white/15 text-white/85'">{{ tag(row) }}</span>
            <span class="title block leading-snug [overflow-wrap:anywhere] md:text-[1.375rem]" :class="number ? 'text-base' : 'text-[1.375rem]'">{{ row.entry.name || '未命名房产' }}</span>
            <template v-if="row.owned">
              <span class="line-clamp-2 text-sm text-white/85 [overflow-wrap:anywhere]">{{ row.residents.map(person => person.name).join('、') || '入住角色未提供' }}，<span class="whitespace-nowrap">{{ row.furniture?.text || '家具未提供' }}</span></span>
              <Meter v-if="row.furniture" class="mt-2.5" game="nte" label="已有的家具" :value="row.furniture.have" :max="row.furniture.total" />
            </template>
          </span>
        </button>
      </li>
    </ul>
  </div>
</template>
