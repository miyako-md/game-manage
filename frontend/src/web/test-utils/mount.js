import './dom.js'
import { after } from 'node:test'
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { build } from 'vite'
import { createApp, h, nextTick } from 'vue'

const root = fileURLToPath(new URL('../../../', import.meta.url))
const SHARED = /^(vue|reka-ui|vue-sonner|vue-input-otp|@vueuse\/core|class-variance-authority|cn)$/

/**
 * Builds the given modules with the site's own Vite config and imports the result, so tests resolve
 * aliases, folders and icons exactly as the published site does. `source` is the text of a module,
 * e.g. `export { default as App } from '@/App.vue'`.
 */
export async function loadWeb(source) {
  const { output } = await build({
    root, configFile: path.join(root, 'vite.web.config.js'), logLevel: 'error',
    plugins: [{ name: 'test-entry', resolveId: id => id === 'test-entry' ? '\0test-entry' : null, load: id => id === '\0test-entry' ? source : null }],
    build: { write: false, minify: false, cssCodeSplit: false, rolldownOptions: { input: 'test-entry', external: SHARED, preserveEntrySignatures: 'strict' } },
  })
  // Inside node_modules, so that the external packages resolve to the copies the tests use.
  const cache = path.join(root, 'node_modules/.cache')
  await mkdir(cache, { recursive: true })
  const folder = await mkdtemp(path.join(cache, 'web-test-'))
  after(() => rm(folder, { recursive: true, force: true }))
  await mkdir(path.join(folder, 'assets'))
  await writeFile(path.join(folder, 'package.json'), '{"type":"module"}')
  const chunks = output.filter(file => file.type === 'chunk')
  await Promise.all(chunks.map(file => writeFile(path.join(folder, file.fileName), file.code)))
  return import(pathToFileURL(path.join(folder, chunks.find(file => file.isEntry).fileName)).href)
}

/** Mounts a component into the page and removes it after the test. Overlays appear in document.body. */
export function mount(t, component, props) {
  const host = document.body.appendChild(document.createElement('div'))
  const app = createApp({ render: () => h(component, props) })
  app.mount(host)
  t.after(() => { app.unmount(); host.remove() })
  return host
}
export async function settle() {
  for (let i = 0; i < 5; i++) { await nextTick(); await new Promise(resolve => setTimeout(resolve)) }
}
export const byText = (node, selector, text) => [...node.querySelectorAll(selector)].find(element => element.textContent.trim() === text)
/** Visible text of the page, without the parts kept for dialogs. */
export const text = (node = document.body) => node.textContent.replace(/\s+/g, ' ').trim()
export const button = (name, node = document.body) => [...node.querySelectorAll('button, a')].find(element => (element.getAttribute('aria-label') || element.textContent.replace(/\s+/g, ' ').trim()) === name)
