import { ref, watch } from 'vue'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { list } from '../../../wuwa-display.js'

const PAGE = 100
/** The saved tower readings of the account on screen. They are extra: a failure here never hides the live record. */
export function useTowerHistory(accountKey, season) {
  const items = ref([]), more = ref(false), state = ref('idle'), error = ref('')
  const request = useWuwaRequest(() => accountKey.value, () => { items.value = []; more.value = false; state.value = 'idle'; error.value = '' })
  async function load(offset = 0) {
    state.value = 'busy'; error.value = ''
    try {
      const answer = await request.run(`history?kind=tower&limit=${PAGE}&offset=${offset}`)
      if (!answer) return
      const rows = list(answer.items), known = new Set(offset ? items.value.map(item => item.id) : [])
      items.value = offset ? [...items.value, ...rows.filter(item => !known.has(item.id))] : rows
      more.value = rows.length > 0 && offset + rows.length < answer.total; state.value = 'ready'
    } catch (failure) { error.value = failure.message; state.value = 'failed' }
  }
  // A new season moves the one before into the archive, so its end is watched as well.
  watch([accountKey, season], ([key]) => { if (key) load() }, { immediate: true })
  return { items, more, state, error, load, older: () => load(items.value.length) }
}
