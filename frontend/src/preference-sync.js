// The overview layout and the calendar marks are one localStorage entry each, and every open tab
// holds a copy. Writing that copy back whole would undo what another tab saved in the meantime.

/** The object stored under `key`, or null when it is missing, damaged or unreadable. */
export function storedObject(key, storage) {
  try {
    const value = JSON.parse((storage || globalThis.localStorage).getItem(key))
    return value && typeof value === 'object' && !Array.isArray(value) ? value : null
  } catch { return null }
}

/** Calls `changed(key)` after another tab writes an entry (null: it cleared them all). Returns a stop function. */
export function onOtherTab(changed) {
  const listen = event => changed(event.key)
  globalThis.addEventListener?.('storage', listen)
  return () => globalThis.removeEventListener?.('storage', listen)
}
