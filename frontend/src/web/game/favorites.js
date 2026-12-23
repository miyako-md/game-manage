import { computed, onScopeDispose, ref, toValue, watch } from 'vue'
import { favoritesOf } from '../../favorites.js'
import { onOtherTab } from '../../preference-sync.js'

export const NO_STARS = '还没有收藏的角色。点卡片右上角的星标，收藏的角色会排在最前面。'
/** The starred ones first; both halves keep their order. */
export const starredFirst = (rows, isStarred) => [...rows.filter(isStarred), ...rows.filter(row => !isStarred(row))]

/**
 * The characters the reader starred, one list per user and character of a game. The current site and other tabs
 * write the same entry, so a change is applied to what is stored now. After a failed save the copy in
 * memory is the newer one and stays the base. `scope` may be a getter: another character has its own list.
 */
export function useFavorites(game, scope) {
  const { key: keyOf, load, save } = favoritesOf(game), key = computed(() => keyOf(toValue(scope)))
  const ids = ref([]), error = ref('')
  let failed = false
  watch(key, () => { const first = load(toValue(scope)); ids.value = first.ids; error.value = first.error || ''; failed = !!first.error }, { immediate: true, flush: 'sync' })
  onScopeDispose(onOtherTab(changed => {
    if (!key.value || failed || (changed !== null && changed !== key.value)) return
    const stored = load(toValue(scope))
    if (!stored.error) ids.value = stored.ids
  }))
  return {
    ids, error, get available() { return !!key.value }, has: id => ids.value.includes(id),
    toggle(id) {
      if (!key.value || !id) return
      const add = !ids.value.includes(id), stored = failed ? null : load(toValue(scope))
      const base = stored && !stored.error ? stored.ids : ids.value
      ids.value = add ? [...new Set([...base, id])] : base.filter(other => other !== id)
      error.value = save(toValue(scope), ids.value).error || ''
      failed = !!error.value
    },
  }
}
