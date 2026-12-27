<script setup>
defineProps({ tone: String, label: Boolean })
</script>
<template>
  <span v-if="tone === 'high' || tone === 'low'" :data-weight="tone" class="mr-1 inline-flex items-center gap-1">
    <span aria-hidden="true" class="inline-block w-3 text-center text-xs" :class="tone === 'high' ? 'text-amber-700 dark:text-amber-300' : 'text-blue-600 dark:text-blue-300'">{{ tone === 'high' ? '★' : '◆' }}</span>
    <span :class="!label && 'sr-only'">{{ tone === 'high' ? '高权重' : '低权重' }}</span>
  </span>
</template>
