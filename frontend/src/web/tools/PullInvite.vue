<script setup>
import { useId } from 'vue'
import { CheckIcon } from '@lucide/vue'
/** Stands where the count would be while there is no record: what the page will tell, and the way there in the slot. */
defineProps({ title: { type: String, required: true }, text: { type: String, required: true }, points: { type: Array, default: () => [] }, note: String })
const id = useId()
</script>
<template>
  <section class="panel flex min-w-0 flex-col gap-5 px-4 pt-5 pb-5 md:px-6 md:pb-6" :aria-labelledby="id">
    <h2 :id="id" class="title section-title min-h-[2.625rem] text-xl whitespace-nowrap md:text-[1.375rem]">{{ title }}</h2>
    <p class="text-[1.0625rem] leading-relaxed text-pretty">{{ text }}</p>
    <ul v-if="points.length" class="flex flex-col gap-2.5"><li v-for="[name, detail] in points" :key="name" class="bg-muted flex items-start gap-3 rounded-md border px-3.5 py-3"><CheckIcon class="mt-0.5 size-5 shrink-0 text-(--line-text)" aria-hidden="true" /><span><b class="block font-semibold">{{ name }}</b><span class="text-muted-foreground text-[13px]">{{ detail }}</span></span></li></ul>
    <div class="mt-auto flex flex-col gap-2"><slot /></div>
    <p v-if="note" class="text-muted-foreground text-[13px] leading-normal">{{ note }}</p>
  </section>
</template>
