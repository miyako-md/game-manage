import { computed } from 'vue'
import { endfieldProviderLabel, endfieldSourceLabel } from '../../../endfield-accounts.js'
import { profileReport } from '../../../endfield-reports.js'
import { collectionState } from '../../../snapshot-state.js'
import { useGame } from '../use-game.js'

/** Kept from an earlier reading: judge this before calling anything full or finished. */
export const isOutdated = snapshot => !!snapshot && !!(snapshot.stale || snapshot.readError || collectionState(snapshot) === 'failed')

/**
 * The two authorizations behind an Endfield page: `hypergryph` holds the draws, `skland` the profile.
 * They are read apart and stay apart. A source with `fallback` was borrowed from another entry
 * and is not proven to be the same character.
 */
export function useSources() {
  const game = useGame(), { state } = game.workspace
  const source = provider => game.sources.value[provider] || null
  function snapshotOf(provider, capability) {
    const own = source(provider)
    if (!own) return null
    const stored = game.sourceSnapshots.value[provider]?.[capability], read = state.readStates[`${provider}:${capability}`]
    // Only the answer for exactly this account and role is shown.
    const valid = stored?.account_id === own.account.account_id && stored?.role_id === own.role
    return { ...(valid ? stored : { payload: null }), reading: read?.status === 'loading' || (!stored && !read), readError: read?.status === 'error' ? read.error : '' }
  }
  const skland = computed(() => source('skland')), hypergryph = computed(() => source('hypergryph'))
  const profile = computed(() => snapshotOf('skland', 'account')), combat = computed(() => snapshotOf('skland', 'combat'))
  const report = computed(() => profileReport(profile.value?.payload))
  return { ...game, source, snapshotOf, skland, hypergryph, profile, combat, report, outdated: computed(() => isOutdated(profile.value)) }
}

/** Says when a page shows an entry that is not paired with the selected one; '' otherwise. */
export function fallbackNote(sources, account, uses) {
  const borrowed = Object.entries(sources).find(([provider, source]) => source.fallback && uses.includes(provider))
  if (!borrowed) return ''
  const [provider, source] = borrowed
  return `本页使用${endfieldProviderLabel(provider)}「${endfieldSourceLabel(source)}」，与当前${endfieldProviderLabel(account?.provider)}未配对为同一角色。`
}
