<script setup>
import { luckOf } from '../tools/pulls.js'
import Picture from './Picture.vue'
import RoleArt from './RoleArt.vue'
/**
 * Tall pictures of what was drawn: { name, count, least, cap, pictures, item }. A weapon is shown whole instead of
 * filling the card, and a character without a picture is drawn by RoleArt.vue from `faces`, `look` and `backdrop`. A row without a count is not a pull; it carries a `note` instead. It is one row that ends where
 * the page ends: what would wrap is cut off, the full list is further down. On a phone each card is a flat line, and five are enough. Few cards keep the shape of a card instead of filling a wide page.
 */
defineProps({ rows: { type: Array, required: true } })
const luck = row => row.luck ?? luckOf(row)
// The mock-up's green is Wuwa's own colour as it reads on a picture; it means an early pull in every game.
const NUMBER = { early: 'text-(--text-wuwa)', late: 'text-(--now)' }, BAR = { early: 'bg-(--line-wuwa)', late: 'bg-(--now)' }
</script>
<template>
  <ol class="grid gap-2.5 md:-mt-1 md:auto-rows-[0px] md:grid-cols-[repeat(auto-fit,minmax(10.125rem,1fr))] md:grid-rows-[minmax(28.75rem,1fr)] md:gap-x-3 md:gap-y-0 md:overflow-hidden md:pt-1" :class="rows.length < 3 ? 'md:max-w-xl' : 'md:max-w-(--room)'" :style="{ '--room': rows.length * 17 + 'rem' }">
    <li v-for="(row, index) in rows" :key="index" class="[--tint:var(--line)] max-md:nth-[n+6]:hidden on-art panel cut group/pull relative isolate h-[7.625rem] overflow-hidden bg-[radial-gradient(100%_65%_at_50%_24%,color-mix(in_oklab,var(--line)_16%,rgb(var(--shade))),rgb(var(--shade))_74%)] transition-[translate,border-color] duration-200 hover:border-[color-mix(in_oklab,var(--line)_55%,transparent)] md:h-auto md:min-h-[28.75rem] md:hover:-translate-y-[3px]">
      <Picture :candidates="row.pictures" eager class="absolute inset-y-0 right-0 -z-10 h-full transition-transform duration-500 group-hover/pull:scale-[1.04]" :class="row.item ? 'w-2/5 object-contain p-3 md:inset-x-0 md:top-[4%] md:h-[58%] md:w-full md:p-4' : 'w-[62%] object-cover object-[50%_14%] md:w-full'">
        <div v-if="!row.item" class="absolute inset-y-0 right-0 -z-10 w-[62%] md:w-full"><RoleArt tall :name="row.name" :look="row.look || 'plate'" :faces="row.faces" :backdrop="row.backdrop" /></div>
        <span v-else class="title absolute inset-y-0 right-0 -z-10 grid w-2/5 place-items-center text-7xl text-(--line) opacity-25 md:inset-x-0 md:bottom-1/3 md:w-full md:text-[9rem]" aria-hidden="true">{{ [...row.name][0] }}</span>
      </Picture>
      <div class="absolute inset-0 flex flex-col justify-center bg-[linear-gradient(90deg,rgb(var(--shade)/0.97)_32%,rgb(var(--shade)/0.72)_52%,transparent_86%)] px-4 md:top-auto md:block md:bg-[linear-gradient(0deg,rgb(var(--shade)/0.96)_36%,rgb(var(--shade)/0.62)_70%,transparent)] md:px-3.5 md:pt-[4.75rem] md:pb-[0.9375rem]">
        <p class="title truncate text-lg md:text-xl" :title="row.name">{{ row.name }}</p>
        <p v-if="row.note != null" class="text-muted-foreground text-sm">{{ row.note }}</p>
        <template v-else>
          <p class="mt-0.5 flex items-baseline gap-1 text-sm"><template v-if="row.count != null"><b class="num text-[2.625rem] leading-none md:text-[3.25rem]" :class="NUMBER[luck(row)]"><span v-if="row.least" class="text-[0.6em]">≥</span>{{ row.count }}</b><span class="text-muted-foreground">抽</span></template><span v-else class="text-muted-foreground flex h-[2.625rem] items-center md:h-[3.25rem]">抽数未知</span></p>
          <span class="bg-track mt-2 block h-1 w-[42%] overflow-hidden rounded-full md:w-full" :class="!(row.cap && row.count != null) && 'invisible'" aria-hidden="true"><i class="block h-full rounded-full" :class="BAR[luck(row)] || 'bg-(--line)'" :style="{ width: Math.min(100, row.count / row.cap * 100) + '%' }" /></span>
        </template>
      </div>
    </li>
  </ol>
</template>
