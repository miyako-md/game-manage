<script setup>
import { useId } from 'vue'
/** A titled part of the page. `plain` leaves out the panel, for content that brings its own surfaces. */
defineProps({ title: { type: String, required: true }, note: String, plain: Boolean })
const id = useId()
</script>
<template>
  <section class="min-w-0" :aria-labelledby="id">
    <header class="flex min-h-8 flex-wrap items-center justify-between gap-x-4 gap-y-2 pb-3">
      <div class="flex flex-wrap items-center gap-x-3"><h2 :id="id" class="title section-title text-lg md:text-xl">{{ title }}</h2><span v-if="note" class="text-muted-foreground text-[13px]">{{ note }}</span></div>
      <slot name="actions" />
    </header>
    <div v-if="!plain" class="panel px-4 py-3 md:px-5 md:py-4"><slot /></div>
    <slot v-else />
  </section>
</template>
