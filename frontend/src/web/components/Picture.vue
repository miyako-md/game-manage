<script setup>
import { computed, ref, watch } from 'vue'
import { safeUrl } from '../../calendar.js'
import { isLocalArt } from '@/app/art.js'
/** The first candidate that loads. The slot stands in while there is none, so a missing picture leaves no gap. */
const props = defineProps({ candidates: { type: Array, default: () => [] }, alt: { type: String, default: '' }, eager: Boolean })
defineOptions({ inheritAttrs: false })
const failed = ref(new Set())
const usable = value => isLocalArt(value) ? value : safeUrl(value)
const urls = computed(() => [...new Set(props.candidates.map(usable).filter(Boolean))])
const current = computed(() => urls.value.find(url => !failed.value.has(url)))
watch(() => urls.value.join('\n'), () => { failed.value = new Set() })
</script>
<template>
  <img referrerpolicy="no-referrer" v-if="current" v-bind="$attrs" :src="current" :alt="alt" :aria-hidden="alt ? undefined : true" :loading="eager ? 'eager' : 'lazy'" decoding="async" @error="failed = new Set([...failed, current])" />
  <slot v-else />
</template>
