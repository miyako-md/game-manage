<script setup>
import { ChevronDownIcon } from '@lucide/vue'
import { Button } from '@/components/ui/button'
/** Opens and closes the rest of a row. */
const open = defineModel({ type: Boolean })
defineProps({ label: { type: String, default: '详情' }, of: { type: String, required: true } })
</script>
<template>
  <Button size="sm" variant="ghost" :aria-expanded="open" :aria-label="`${of}，${open ? '收起' : label}`" @click="open = !open">{{ open ? '收起' : label }}<ChevronDownIcon data-icon="inline-end" class="transition-transform" :class="open && 'rotate-180'" /></Button>
</template>
