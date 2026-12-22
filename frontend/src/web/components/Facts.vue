<script setup>
/** Label and value rows: [label, value, note]. A value the source did not give reads 未提供. */
defineProps({ rows: { type: Array, required: true }, wide: Boolean })
</script>
<template>
  <dl class="grid" :class="wide ? 'gap-x-8 sm:grid-cols-2' : ''">
    <div v-for="[label, value, note] in rows" :key="label" class="grid grid-cols-[minmax(5rem,auto)_minmax(0,1fr)] gap-x-4 border-b py-2">
      <dt class="text-muted-foreground">{{ label }}</dt>
      <dd class="text-right [overflow-wrap:anywhere]"><span :class="value == null || value === '' ? 'text-muted-foreground' : 'font-medium'">{{ value == null || value === '' ? '未提供' : value }}</span><span v-if="note" class="text-muted-foreground block text-[13px]">{{ note }}</span></dd>
    </div>
  </dl>
</template>
