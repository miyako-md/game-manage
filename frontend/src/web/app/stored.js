import { onScopeDispose, ref, watch } from 'vue'
import { onOtherTab, storedObject } from '../../preference-sync.js'
import { calendarEventKey, calendarStorageKey } from '../../calendar-tools.js'
import { cycle, loadPreferences, modules, latestPreferences, overviewStorageKey, reorder, savePreferences } from '../../overview-planner.js'

// Both entries are shared with the current site and with every open tab. A change is therefore applied
// to what is stored now. After a failed save the copy in memory is the newer one, so it stays the base.
const TASK_LIMIT = 30

/** Followed, finished and reminded events: one mark per calendarEventKey, the same on every page. */
export function useMarks(user) {
  const marks = ref({}), failed = ref(false)
  const key = () => calendarStorageKey(user.value)
  watch(user, () => { marks.value = storedObject(key()) || {}; failed.value = false }, { immediate: true, flush: 'sync' })
  onScopeDispose(onOtherTab(changed => { if ((changed === null || changed === key()) && !failed.value) marks.value = storedObject(key()) || {} }))
  const markOf = event => marks.value[calendarEventKey(event)] || {}
  function change(event, patch) {
    const id = calendarEventKey(event)
    if (!failed.value) marks.value = storedObject(key()) || marks.value
    const next = { ...marks.value[id], ...patch }
    if (next.follow || next.done || next.hours) marks.value[id] = next
    else delete marks.value[id]
    try { localStorage.setItem(key(), JSON.stringify(marks.value)); failed.value = false } catch { failed.value = true }
  }
  return { all: marks, failed, markOf, change }
}

/** The modules, the order of the games and the reader's own tasks on the first page. */
export function usePlanner(user) {
  const saved = ref(loadPreferences(user.value)), failed = ref(false)
  watch(user, scope => { saved.value = loadPreferences(scope); failed.value = false }, { flush: 'sync' })
  onScopeDispose(onOtherTab(changed => { if ((changed === null || changed === overviewStorageKey(user.value)) && !failed.value) saved.value = loadPreferences(user.value) }))
  function change(apply) {
    if (!failed.value) saved.value = latestPreferences(user.value, saved.value)
    apply(saved.value)
    failed.value = !savePreferences(user.value, saved.value)
  }
  const shows = module => !saved.value.hidden.includes(module)
  return {
    saved, failed, shows,
    isLastModule: module => shows(module) && Object.keys(modules).filter(shows).length === 1,
    toggleModule(module) {
      const hide = shows(module)
      change(value => {
        value.hidden = value.hidden.filter(other => other !== module)
        // At least one module stays, also when another tab hid the rest.
        if (hide && Object.keys(modules).length - value.hidden.length > 1) value.hidden.push(module)
      })
    },
    moveGame(games, index, step) { const order = reorder(games, index, step); change(value => { value.order = order }) },
    isFull: () => saved.value.tasks.length >= TASK_LIMIT,
    /** Returns false when there is no room left, also when another tab filled the list. */
    addTask({ name, daily, priority }) {
      const task = { id: crypto.randomUUID(), name: name.trim().slice(0, 48), daily, priority }
      let added = false
      if (task.name) change(value => { if (value.tasks.length < TASK_LIMIT) { value.tasks.push(task); added = true } })
      return added
    },
    toggleTask(task, now) { change(value => { const item = value.tasks.find(other => other.id === task.id); if (item) item.checked = task.done ? null : cycle(now, task.daily) }) },
    removeTask(id) { change(value => { value.tasks = value.tasks.filter(task => task.id !== id) }) },
  }
}
