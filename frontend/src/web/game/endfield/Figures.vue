<script setup>
/** A row of numbers: [label, value, note]. An unknown value is a small word, never a big number. */
defineProps({ rows: { type: Array, required: true } })
const missing = value => value == null || value === '' || value === '未知' || value === '—'
</script>
<template>
  <dl class="flex flex-wrap gap-x-10 gap-y-3"><div v-for="[label, value, note] in rows" :key="label"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="flex min-h-8 flex-wrap items-baseline gap-x-1.5"><span :class="missing(value) ? 'text-muted-foreground self-center' : 'text-2xl font-semibold'">{{ value ?? '未知' }}</span><span v-if="note" class="text-muted-foreground text-[13px]">{{ note }}</span></dd></div></dl>
</template>
