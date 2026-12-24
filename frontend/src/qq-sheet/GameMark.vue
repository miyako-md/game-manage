<script setup>
defineProps({ game: { type: String, default: '' } })
</script>
<template>
  <svg v-if="game==='wuthering_waves'" class="mk" viewBox="0 0 34 34" fill="none" stroke="currentColor" stroke-width="4"><path d="M31 17A14 14 0 1 1 17 3"/><circle cx="17" cy="17" r="5" fill="currentColor" stroke="none"/></svg>
  <svg v-else-if="game==='nte'" class="mk" viewBox="0 0 34 34" fill="currentColor"><path d="M12 2h10L12 32H2zM26 2h6L22 32h-6z"/></svg>
  <svg v-else-if="game==='endfield'" class="mk" viewBox="0 0 34 34" fill="currentColor"><path d="M2 2h30v8H10v22H2z"/><path d="M18 18h14v14H18z"/></svg>
  <svg v-else class="mk" viewBox="0 0 34 34"><path fill="#38d4b7" d="M8 3h6L6 31H0z"/><path fill="#ff4d8d" d="M18 3h6l-8 28h-6z"/><path fill="#ffd400" d="M28 3h6l-8 28h-6z"/></svg>
</template>
