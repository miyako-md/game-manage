<script setup>
/** A few numbers side by side: [label, value, note]. What is not known is a small word, never a big one. */
defineProps({ rows: { type: Array, required: true } })
const missing = value => value == null || value === '' || value === '未知'
</script>
<template>
  <dl class="flex flex-wrap gap-x-8 gap-y-3"><div v-for="[label, value, note] in rows" :key="label" class="min-w-0"><dt class="text-muted-foreground text-[13px]">{{ label }}</dt><dd class="flex min-h-8 flex-wrap items-baseline gap-x-1.5"><span v-if="missing(value)" class="text-muted-foreground self-center">{{ value || '未提供' }}</span><b v-else class="leading-8 [overflow-wrap:anywhere]" :class="/[\u4e00-\u9fff]/.test(value) ? 'text-lg font-semibold' : 'num text-2xl'">{{ value }}</b><span v-if="note" class="text-muted-foreground text-[13px]">{{ note }}</span></dd></div></dl>
</template>
