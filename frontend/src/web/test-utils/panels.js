import { button, loadWeb, mount, text } from './mount.js'
import { h, nextTick, ref } from 'vue'

const { configureHttpClient, invalidateSession, provideWorkspace, ...panels } = await loadWeb(`
  export { default as BilibiliGrant } from '@/accounts/admin/BilibiliGrant.vue'
  export { default as BilibiliCollection } from '@/accounts/admin/BilibiliCollection.vue'
  export { default as GuideUpdates } from '@/accounts/admin/GuideUpdates.vue'
  export { default as QqGroups } from '@/accounts/admin/QqGroups.vue'
  export { default as QqBinding } from '@/accounts/QqBinding.vue'
  export { default as SklandConnect } from '@/accounts/SklandConnect.vue'
  export { default as SignIn } from '@/shell/SignIn.vue'
  export { provideWorkspace } from '@/app/workspace.js'
  export { configureHttpClient, invalidateSession } from '@/../http-client.js'
`)
export { button, invalidateSession, text }

/** Lets answers and the renders after them happen, also while the test holds the clock. */
export async function turn(times = 8) { for (let i = 0; i < times; i++) { await new Promise(resolve => setImmediate(resolve)); await nextTick() } }
export const click = async (name, page) => { button(name, page).click(); await turn() }
export const type = async (id, value) => { const field = document.getElementById(id); field.value = value; field.dispatchEvent(new Event('input', { bubbles: true })); await turn(2) }
export const submit = async id => { document.getElementById(id).closest('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })); await turn() }

/**
 * One panel on its own. `answer(method, path, body)` is the server: it returns a body, a number for a status,
 * { status, body } or a Promise, and may throw like a lost connection. Requests ignore being aborted, so that
 * late answers do arrive. `calls` lists them without the token request.
 */
export async function openPanel(t, name, answer, { workspace = {}, props } = {}) {
  configureHttpClient({ mode: 'cloud' })
  const calls = []
  t.mock.method(globalThis, 'fetch', async (path, { method, body, headers, signal }) => {
    if (path === '/api/identity/csrf') return new Response('{"csrf_token":"token"}')
    const sent = body && JSON.parse(body)
    calls.push({ method, path, body: sent, token: headers['X-CSRF-Token'], signal })
    const value = await answer(method, path, sent)
    const { status, body: data } = typeof value === 'number' ? { status: value, body: {} } : value?.status && value.body ? value : { status: 200, body: value ?? {} }
    return new Response(JSON.stringify(data), { status })
  })
  const page = mount(t, { setup() { provideWorkspace({ now: ref(Date.now()), ...workspace }); return () => h(panels[name], props) } })
  await turn()
  return { page, calls, asked: (method, end) => calls.filter(call => call.method === method && call.path.endsWith(end)) }
}
