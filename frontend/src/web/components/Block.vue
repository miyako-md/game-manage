<script setup>
import { useId } from 'vue'
defineProps({ title: { type: String, required: true }, note: String })
const id = useId()
</script>
<template>
  <section class="border-foreground min-w-0 border-t-2 pt-3" :aria-labelledby="id">
    <header class="flex min-h-8 flex-wrap items-center justify-between gap-x-4 gap-y-2 pb-2">
      <div class="flex flex-wrap items-baseline gap-x-2"><h2 :id="id" class="text-base font-semibold">{{ title }}</h2><span v-if="note" class="text-muted-foreground text-[13px]">{{ note }}</span></div>
      <slot name="actions" />
    </header>
    <slot />
  </section>
</template>
