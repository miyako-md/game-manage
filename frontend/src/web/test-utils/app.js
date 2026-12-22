import { loadWeb, mount } from './mount.js'
import { createFakeCloud } from './fake-cloud.js'

const { App, configureHttpClient } = await loadWeb(`
  export { default as App } from '@/App.vue'
  export { configureHttpClient } from '@/../http-client.js'
`)

const asking = () => document.querySelector('[role=alertdialog][data-state=open]')
/** The question on screen, and the reader's click on one of its two buttons. */
export const question = { get open() { return !!asking() }, get title() { return text(asking().querySelector('[data-slot=alert-dialog-title]')) } }
export function settleQuestion(agreed) { const [cancel, action] = asking().querySelectorAll('[data-slot=alert-dialog-footer] button'); (agreed ? action : cancel).click() }

/** Repeats a check until it returns something truthy; the pages load their own code on demand. */
export async function until(check, what = 'the expected state') {
  for (let attempt = 0; attempt < 400; attempt++) {
    const found = check()
    if (found) return found
    await new Promise(resolve => setTimeout(resolve, 10))
  }
  throw new Error(`Timed out waiting for ${what}. The page says: ${document.body.textContent.replace(/\s+/g, ' ').slice(0, 600)}`)
}
/** Visible text of the page, without the parts kept for dialogs. */
export const text = (node = document.body) => node.textContent.replace(/\s+/g, ' ').trim()
export const button = (name, node = document.body) => [...node.querySelectorAll('button, a')].find(element => (element.getAttribute('aria-label') || element.textContent.replace(/\s+/g, ' ').trim()) === name)

/** The whole site against an invented cloud (fake-cloud.js), opened at an address. */
export async function openApp(t, { hash = '#/', cloud = createFakeCloud(), storage = {} } = {}) {
  localStorage.clear()
  for (const [key, value] of Object.entries(storage)) localStorage.setItem(key, value)
  configureHttpClient({ mode: 'cloud' })
  t.mock.method(globalThis, 'fetch', (path, init) => cloud.respond(path, init))
  history.replaceState(null, '', '/next.html' + hash)
  const page = mount(t, App)
  return { page, cloud, visit(next) { history.pushState(null, '', next); dispatchEvent(new HashChangeEvent('hashchange')) } }
}
