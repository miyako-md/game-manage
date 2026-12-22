import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { build } from 'vite'
import { iconFiles, importUsedIcons } from '../../used-icons.js'

const root = fileURLToPath(new URL('../../', import.meta.url))
const seen = new Set()
const { output } = await build({ root, configFile: path.join(root, 'vite.web.config.js'), logLevel: 'error', build: { write: false },
  plugins: [{ name: 'seen', moduleParsed: ({ id }) => { seen.add(id.replaceAll('\\', '/')) } }] })
const css = output.filter(file => file.fileName.endsWith('.css')).map(file => file.source).join('\n')

test('the second build adds only its page and its own files to the folder the first build owns', () => {
  const names = output.map(file => file.fileName)
  assert.deepEqual(names.filter(name => !/^assets\/web-[^/]+\.(js|css|woff2)$/.test(name)), ['next.html'])
})

test('the redesigned site shares logic with the current one, never its components or styles', () => {
  const own = [...seen].filter(id => id.includes('/frontend/src/') && !id.includes('/frontend/src/web/')).map(id => id.split('/frontend/src/')[1])
  assert.deepEqual(own.filter(id => !/^[\w-]+\.(js|json)$/.test(id)), [])
  assert.doesNotMatch(css, /Geist|--game-wuwa/)
})

test('components keep the state variants they are written with', () => {
  assert.match(css, /data-orientation=["']?horizontal/)
  assert.match(css, /data-state=["']?open/)
  assert.match(css, /\[data-theme=["']?dark["']?\]/)
})

test('styles and fonts come from this site only (adding a component can insert a Google Fonts import)', () => {
  assert.doesNotMatch(css, /@import|url\(["']?(https?:)?\/\//)
})

test('only the icons in use are read, by the names the package exports', () => {
  const icons = [...seen].filter(id => /@lucide\/vue\/dist\/esm\/icons\//.test(id))
  assert.ok(icons.length > 0 && icons.length < 100, `${icons.length} icons`)
  const files = iconFiles(readFileSync(path.join(root, 'node_modules/@lucide/vue/dist/esm/lucide-vue.mjs'), 'utf8'))
  assert.equal(importUsedIcons("import { SunIcon, TriangleAlertIcon as Warn } from '@lucide/vue'\nlet a", files),
    "import SunIcon from '@lucide/vue/dist/esm/icons/sun.mjs';import Warn from '@lucide/vue/dist/esm/icons/triangle-exclamation-point.mjs';\nlet a")
  assert.throws(() => importUsedIcons("import { NoSuchIcon } from '@lucide/vue'", files), /Unknown icon NoSuchIcon/)
})
