import { computed, onScopeDispose, ref } from 'vue'

/** Seconds as 4:05. */
export const minutes = seconds => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
/** Seconds left of something that ends. It follows the clock, so a page that slept shows the right time again. */
export function useCountdown() {
  const now = ref(Date.now()), end = ref(0)
  const timer = setInterval(() => { now.value = Date.now() }, 1000)
  onScopeDispose(() => clearInterval(timer))
  return { left: computed(() => Math.max(0, Math.ceil((end.value - now.value) / 1000))), start(seconds) { now.value = Date.now(); end.value = now.value + (Number(seconds) || 0) * 1000 } }
}
