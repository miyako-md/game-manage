<script setup>
import Picture from './Picture.vue'
/** The first figures of a character, [label, value], and what it carries: { label, name, note, pictures }. An unknown value is a word, never a large zero. */
defineProps({ numbers: { type: Array, required: true }, gear: { type: Object, required: true } })
const missing = value => value == null || value === '' || value === '未知'
</script>
<template>
  <div class="flex flex-wrap items-stretch gap-2.5 md:gap-3">
    <dl class="flex gap-2.5"><div v-for="[label, value] in numbers" :key="label" class="bg-muted min-w-18 rounded-[min(var(--radius),0.625rem)] border px-3 py-2 md:min-w-20"><dt class="text-muted-foreground text-[12.5px] whitespace-nowrap">{{ label }}</dt><dd :class="missing(value) ? 'text-muted-foreground pt-2.5' : 'num mt-0.5 text-[2rem] leading-[1.05] md:text-[2.375rem]'">{{ missing(value) ? '未知' : value }}</dd></div></dl>
    <div class="bg-muted flex min-w-0 flex-[1_1_10.5rem] items-center gap-3 rounded-[min(var(--radius),0.625rem)] border px-3 py-2" role="group" :aria-label="gear.label"><Picture :candidates="gear.pictures || []" class="size-12 shrink-0 object-contain" /><p class="min-w-0 leading-snug"><span class="text-muted-foreground block text-[12.5px]">{{ gear.label }}</span><b class="block font-bold [overflow-wrap:anywhere]">{{ gear.name }}</b><span v-if="gear.note" class="text-muted-foreground block text-[12.5px]">{{ gear.note }}</span></p></div>
  </div>
</template>
