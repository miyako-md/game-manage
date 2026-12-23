import { computed, reactive, toRefs, watch } from 'vue'
import { useWuwaRequest } from '../../../wuwa-api.js'
import { PAGE } from './gacha.js'

/** The archive of imported pulls of one account. Reading it never contacts the game; new records come in through GachaImport.vue. */
export function useArchive(accountKey) {
  const start = () => ({ archive: null, offset: 0, busy: false, error: '', outcome: null, saving: false })
  const state = reactive(start()), request = useWuwaRequest(accountKey), exporter = useWuwaRequest(accountKey)
  async function load(page = 0) {
    state.busy = true; state.error = ''
    try {
      const answer = await request.run(`gacha?limit=${PAGE}&offset=${page}`)
      if (answer) Object.assign(state, { archive: answer, offset: page, busy: false })
    } catch (failure) { state.error = failure.message; state.busy = false }
  }
  /** Large archives come in parts; each one is a file that can be imported again on its own. */
  async function save() {
    state.saving = true; state.error = ''
    try {
      for (let next = 0; next != null;) {
        const part = await exporter.run(`gacha/export?limit=2000&offset=${next}`)
        if (!part) return
        const link = document.createElement('a'), url = URL.createObjectURL(new Blob([JSON.stringify(part)], { type: 'application/json' }))
        link.href = url; link.download = `wuwa-gacha-${next}.json`; link.click(); URL.revokeObjectURL(url)
        next = part.export_page?.next_offset ?? null
      }
    } catch (failure) { state.error = failure.message } finally { state.saving = false }
  }
  watch(accountKey, key => { Object.assign(state, start()); if (key) load() }, { immediate: true })
  return { ...toRefs(state), empty: computed(() => state.archive?.state === 'need_import' || (!state.archive?.total && !state.archive?.aggregates?.total)), load, save }
}
