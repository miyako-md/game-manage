// A browser for component tests. Vue and Reka UI look for `document` while they load, so this module
// has to be imported before them.
import { Window } from 'happy-dom'

export const window = new Window({ url: 'https://game.example/next.html', width: 1280, height: 800 })
// Node has classes of its own for these names, and happy-dom accepts only its own.
const REPLACED = new Set(['window', 'document', 'navigator', 'location', 'history', 'localStorage', 'sessionStorage', 'getComputedStyle', 'matchMedia',
  'Event', 'EventTarget', 'CustomEvent', 'KeyboardEvent', 'MouseEvent', 'PointerEvent', 'FocusEvent', 'InputEvent', 'StorageEvent',
  'addEventListener', 'removeEventListener', 'dispatchEvent'])
const names = new Set()
for (let level = window; level && level !== Object.prototype; level = Object.getPrototypeOf(level))
  for (const name of Object.getOwnPropertyNames(level)) names.add(name)
for (const name of names) {
  if (!REPLACED.has(name) && name in globalThis) continue
  const value = name === 'window' ? window : window[name]
  if (value === undefined) continue
  const bound = typeof value === 'function' && !/^[A-Z]/.test(name) ? value.bind(window) : value
  Object.defineProperty(globalThis, name, { configurable: true, writable: true, value: bound })
}
