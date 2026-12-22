<script setup>
import { CircleAlertIcon, InfoIcon, TriangleAlertIcon } from '@lucide/vue'
/** A message about the page's data. `error` interrupts a screen reader; the other tones wait their turn. */
defineProps({ title: String, tone: { type: String, default: 'info' } })
const ICONS = { info: InfoIcon, warning: TriangleAlertIcon, error: CircleAlertIcon }
</script>
<template>
  <div :role="tone === 'error' ? 'alert' : 'status'" class="bg-card flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg border px-3.5 py-2.5" :class="tone === 'error' && 'border-destructive/50'">
    <component :is="ICONS[tone]" class="size-4 shrink-0" :class="tone === 'info' ? 'text-muted-foreground' : 'text-destructive'" aria-hidden="true" />
    <div class="min-w-48 flex-1 [overflow-wrap:anywhere]"><p v-if="title" class="font-medium">{{ title }}</p><div v-if="$slots.default" class="text-muted-foreground"><slot /></div></div>
    <slot name="action" />
  </div>
</template>
