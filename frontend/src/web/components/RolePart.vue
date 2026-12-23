<script setup>
/** One part of a character's panel: a quiet heading with a note beside it, its buttons, and the content. */
defineProps({ title: { type: String, required: true }, note: String })
</script>
<template>
  <section class="mt-5 min-w-0" :aria-label="title">
    <div class="mb-2 flex min-h-6 flex-wrap items-center justify-between gap-x-3 gap-y-1"><h3 class="text-muted-foreground text-[13.5px] font-bold">{{ title }}<span v-if="note" class="ml-2 font-normal">{{ note }}</span></h3><div v-if="$slots.actions" class="flex flex-wrap items-center gap-1"><slot name="actions" /></div></div>
    <slot />
  </section>
</template>
