<script setup>
import { Button } from '@/components/ui/button'
import StatWeight from './StatWeight.vue'

// A local view choice only. Do not close a weight editor containing unsaved work.
const original = defineModel({ type: Boolean, default: false })
defineProps({ editing: Boolean, marks: Map })
</script>
<template>
  <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
    <div role="group" aria-label="装备评分方式" class="bg-muted inline-flex rounded-(--button-radius) p-0.5">
      <Button v-for="(label, index) in ['管家推荐', '原有评分']" :key="label" size="sm"
              :variant="original === !!index ? 'outline' : 'ghost'" :aria-pressed="original === !!index"
              :disabled="editing && !index" @click="original = !!index">{{ label }}</Button>
    </div>
    <div v-if="!original && marks?.size" class="text-muted-foreground inline-flex gap-2 text-[13px]">
      <StatWeight tone="high" label /><StatWeight tone="low" label />
    </div>
  </div>
</template>
