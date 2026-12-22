import { onScopeDispose, reactive } from 'vue'
import { getLedgerRecords, getLedgerRules, getLedgerSummary } from '../../../nte-gacha-api.js'

export const PAGE = 100
/**
 * The pulls this character's owner imported. Nothing in it comes from the community statistics.
 * Answers that arrive after leaving, or for another page of records, are dropped.
 */
export function useLedger() {
  const state = reactive({ summary: null, rules: [], records: [], total: null, pool: '', offset: 0, loading: false, error: '', recordsError: '' })
  let ticket = 0, page = 0
  onScopeDispose(() => { ticket++; page++ })
  async function readRecords() {
    const mine = ++page
    state.recordsError = ''
    try { const answer = await getLedgerRecords(state.pool, state.offset); if (mine === page) { state.records = answer.records || []; state.total = answer.total ?? null } }
    catch (failure) { if (mine === page && failure.name !== 'AbortError') state.recordsError = failure.message }
  }
  async function read() {
    const mine = ++ticket
    state.loading = true; state.error = ''
    try {
      const [summary, rules] = await Promise.all([getLedgerSummary(), getLedgerRules()])
      if (mine !== ticket) return
      state.summary = summary; state.rules = rules.rules || []
      await readRecords()
    } catch (failure) { if (mine === ticket && failure.name !== 'AbortError') state.error = failure.message }
    finally { if (mine === ticket) state.loading = false }
  }
  function show(pool, offset = 0) { state.pool = pool; state.offset = offset; return readRecords() }
  return { state, read, readRecords, show }
}
