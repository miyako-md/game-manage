<script setup>
import { useId } from 'vue'
import Picture from './Picture.vue'
/** A titled part of the page. `plain` leaves out the panel, for content that brings its own surfaces.
    `art` is a picture that fades out behind the content's right side. */
defineProps({ title: { type: String, required: true }, note: String, plain: Boolean, art: String })
const id = useId()
</script>
<template>
  <section class="min-w-0" :aria-labelledby="id">
    <header class="flex min-h-8 flex-wrap items-center justify-between gap-x-4 gap-y-2 pb-3">
      <div class="flex flex-wrap items-center gap-x-3"><h2 :id="id" class="title section-title text-lg md:text-xl">{{ title }}</h2><span v-if="note" class="text-muted-foreground text-[13px]">{{ note }}</span></div>
      <slot name="actions" />
    </header>
    <div v-if="!plain" class="panel relative isolate px-4 py-3 md:px-5 md:py-4" :class="art && 'overflow-hidden'"><Picture v-if="art" :candidates="[art]" class="absolute inset-y-0 right-0 -z-10 h-full w-full object-cover object-[50%_22%] opacity-25 [mask-image:linear-gradient(90deg,transparent_15%,#000)] md:w-3/5 md:opacity-35" /><slot /></div>
    <slot v-else />
  </section>
</template>
