<script setup>
import { computed } from 'vue'
import Facts from '@/components/Facts.vue'
import { fieldText, fieldsOf, isScalar, oneLine } from './fields.js'
/** Shows any part of a payload without dropping a field, for parts whose shape the source may change. */
const props = defineProps({ data: null, exclude: { type: Array, default: () => [] } })
const parts = computed(() => fieldsOf(props.data, props.exclude))
</script>
<template>
  <p v-if="isScalar(data)">{{ fieldText(data) }}</p>
  <template v-else-if="Array.isArray(data)">
    <p v-if="!data.length" class="text-muted-foreground">没有条目</p>
    <p v-else-if="data.every(isScalar)">{{ data.map(fieldText).join('、') }}</p>
    <ul v-else><li v-for="(item, index) in data" :key="index" class="border-b py-2"><template v-if="oneLine(item)">{{ oneLine(item) }}</template><FieldTree v-else :data="item" /></li></ul>
  </template>
  <div v-else class="flex flex-col gap-3">
    <Facts v-if="parts.flat.length" :rows="parts.flat" wide />
    <div v-for="[label, item] in parts.nested" :key="label"><p class="text-muted-foreground">{{ label }}</p><p v-if="oneLine(item)" class="font-medium">{{ oneLine(item) }}</p><div v-else class="mt-1 border-l pl-3"><FieldTree :data="item" /></div></div>
    <details v-if="parts.other.length"><summary class="text-muted-foreground cursor-pointer">来源的其他内容（{{ parts.other.length }}）</summary><dl class="mt-1"><div v-for="[key, item] in parts.other" :key="key" class="border-b py-2"><dt class="text-muted-foreground text-[13px] [overflow-wrap:anywhere]">{{ key }}</dt><dd class="[overflow-wrap:anywhere]"><FieldTree :data="item" /></dd></div></dl></details>
  </div>
</template>
