<script setup>
import { useId } from 'vue'
/** A panel of settings with its title inside, one SettingRow under the other. */
defineProps({ title: { type: String, required: true }, note: String })
const id = useId()
</script>
<template>
  <section class="panel min-w-0 px-4 pt-4 pb-1.5 md:px-6 md:pt-5 md:pb-2.5" :aria-labelledby="id">
    <header class="flex min-h-8 flex-wrap items-center gap-x-3 gap-y-1 pb-3.5"><h2 :id="id" class="title text-xl md:text-[22px]">{{ title }}</h2><span v-if="note" class="text-muted-foreground text-[13px]">{{ note }}</span><div v-if="$slots.actions" class="ml-auto pointer-coarse:-my-1.5"><slot name="actions" /></div></header>
    <slot />
  </section>
</template>
