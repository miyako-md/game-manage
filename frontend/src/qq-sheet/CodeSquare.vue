<script setup>
import { drawCode } from './qr-code.js'
/** Black on white with its own quiet zone, whatever the colours of the page. */
const props = defineProps({ rows: { type: Array, required: true } })
const { size, pixels, quiet, dark } = drawCode(props.rows)
</script>
<template><svg class="qr" :width="pixels" :height="pixels" :viewBox="`-${quiet} -${quiet} ${size} ${size}`" shape-rendering="crispEdges" role="img" aria-label="二维码"><rect :x="-quiet" :y="-quiet" :width="size" :height="size" fill="#fff" /><path :d="dark" fill="#000" /></svg></template>
