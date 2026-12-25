import { onScopeDispose, ref, watch } from 'vue'
import { onOtherTab, storedObject } from '../../preference-sync.js'

/**
 * Whether the list of every game's stamina stands on the page. The first screen says the same, so it does only
 * when asked for. It is kept apart from the preferences of overview-planner.js, which the Windows version shares.
 */
export function useStaminaList(user) {
  const key = () => 'gm-today-v1:cloud:' + user.value, read = () => storedObject(key())?.stamina === true, shown = ref(read())
  watch(user, () => { shown.value = read() }, { flush: 'sync' })
  onScopeDispose(onOtherTab(changed => { if (changed === null || changed === key()) shown.value = read() }))
  function show(on) { shown.value = on; try { localStorage.setItem(key(), JSON.stringify({ stamina: on })) } catch { /* It then holds for this page only. */ } }
  return { shown, show }
}
