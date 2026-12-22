import { onScopeDispose, ref } from 'vue'
import { favoritesKey, loadFavorites, saveFavorites } from '../../../nte-roles.js'
import { onOtherTab } from '../../../preference-sync.js'

/**
 * The characters the reader starred, one list per user and character. The current site and other tabs
 * write the same entry, so a change is applied to what is stored now. After a failed save the copy in
 * memory is the newer one and stays the base.
 */
export function useFavorites(scope) {
  const key = favoritesKey(scope), first = loadFavorites(scope)
  const ids = ref(first.ids), error = ref(first.error || '')
  let failed = !!first.error
  onScopeDispose(onOtherTab(changed => {
    if (!key || failed || (changed !== null && changed !== key)) return
    const stored = loadFavorites(scope)
    if (!stored.error) ids.value = stored.ids
  }))
  return {
    ids, error, available: !!key, has: id => ids.value.includes(id),
    toggle(id) {
      if (!key || !id) return
      const add = !ids.value.includes(id), stored = failed ? null : loadFavorites(scope)
      const base = stored && !stored.error ? stored.ids : ids.value
      ids.value = add ? [...new Set([...base, id])] : base.filter(other => other !== id)
      error.value = saveFavorites(scope, ids.value).error || ''
      failed = !!error.value
    },
  }
}
