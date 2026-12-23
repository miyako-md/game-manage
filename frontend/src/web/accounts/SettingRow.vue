<script setup>
/** One setting: its name and a sentence on the left, what can be done on the right, and below both what that opens. */
defineProps({ name: { type: String, required: true }, note: String, warn: Boolean })
</script>
<template>
  <div class="border-t py-3.5">
    <div class="flex min-h-[2.625rem] flex-wrap items-center justify-between gap-x-5 gap-y-2.5">
      <div class="min-w-0 flex-1 basis-40"><h3 class="text-[15px] font-semibold [overflow-wrap:anywhere]">{{ name }}</h3><p v-if="note" class="mt-0.5 max-w-prose text-[13.5px] [overflow-wrap:anywhere]" :class="warn ? 'text-destructive' : 'text-muted-foreground'">{{ note }}</p><slot name="note" /></div>
      <div v-if="$slots.default" class="flex flex-wrap items-center gap-2"><slot /></div>
    </div>
    <div v-if="$slots.more" class="pt-3.5"><slot name="more" /></div>
  </div>
</template>
