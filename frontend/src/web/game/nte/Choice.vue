<script setup>
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
/** One menu. `options` are [value, label]; an empty value is allowed and stands for 全部 or 未填写. */
defineProps({ modelValue: { type: String, default: '' }, options: { type: Array, required: true }, label: { type: String, required: true }, id: String, size: { type: String, default: 'sm' }, disabled: Boolean, wide: Boolean })
const emit = defineEmits(['update:modelValue'])
const NONE = '-'
</script>
<template>
  <Select :model-value="modelValue || NONE" :disabled="disabled" @update:model-value="value => emit('update:modelValue', value === NONE ? '' : value)">
    <SelectTrigger :id="id" :size="size" :aria-label="label" :class="wide && 'w-full min-w-0'"><SelectValue /></SelectTrigger>
    <SelectContent><SelectGroup><SelectItem v-for="[value, text] in options" :key="value" :value="value || NONE">{{ text }}</SelectItem></SelectGroup></SelectContent>
  </Select>
</template>
