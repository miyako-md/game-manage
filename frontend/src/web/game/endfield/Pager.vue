<script setup>
import { Button } from '@/components/ui/button'
/** Pages of a list: where it stands, one step back, one step on. */
defineProps({ offset: { type: Number, required: true }, size: { type: Number, required: true }, total: { type: Number, required: true }, busy: Boolean })
const emit = defineEmits(['turn'])
</script>
<template>
  <div v-if="total > size" class="mt-3 flex flex-wrap items-center gap-2"><Button size="sm" variant="outline" :disabled="busy || offset === 0" @click="emit('turn', Math.max(0, offset - size))">上一页</Button><Button size="sm" variant="outline" :disabled="busy || offset + size >= total" @click="emit('turn', offset + size)">下一页</Button><span class="text-muted-foreground" role="status">第 {{ offset + 1 }} 至 {{ Math.min(offset + size, total) }} 项，共 {{ total }} 项</span></div>
</template>
