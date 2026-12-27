import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { existsSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { buildVersion } from './build-version.js'

const version = buildVersion(fileURLToPath(new URL('..', import.meta.url)))

// Optional, user-owned artwork stays outside the public repository.
const localGameIcons = Object.fromEntries(
  ['nte', 'wuthering_waves', 'endfield', 'arknights', 'star_rail'].flatMap(id => {
    const file = ['png', 'jpg', 'webp', 'svg'].map(ext => `${id}.${ext}`)
      .find(name => existsSync(new URL(`./public/local-game-icons/${name}`, import.meta.url)))
    return file ? [[id, `/local-game-icons/${file}`]] : []
  }),
)

// Only these three version-pinned assets may be served to the offline OCR worker.
const ocrFiles = new Map(Object.entries({
  'worker.min.js': 'tesseract.js/dist/worker.min.js',
  'core.wasm.js': 'tesseract.js-core/tesseract-core-lstm.wasm.js',
  'chi_sim.traineddata.gz': '@tesseract.js-data/chi_sim/4.0.0_best_int/chi_sim.traineddata.gz',
}).map(([file, source]) => ['/ocr/v6/' + file, new URL('./node_modules/' + source, import.meta.url)]))
const offlineOCR = {
  name: 'offline-ocr',
  configureServer(server) {
    server.middlewares.use((req, res, next) => {
      const source = ocrFiles.get(req.url)
      if (!source) return next()
      res.setHeader('Content-Type', req.url.endsWith('.js') ? 'text/javascript' : 'application/octet-stream')
      res.end(readFileSync(source))
    })
  },
  generateBundle() {
    for (const [path, source] of ocrFiles)
      this.emitFile({type:'asset', fileName:path.slice(1), source:readFileSync(source)})
  },
}

/** The QQ pictures carry Noto Sans SC in about a hundred files a weight, and Chromium reads the few it needs.
    The older .woff copies would only double the release. */
const sheetFont = { name: 'sheet-font', enforce: 'pre', transform: (code, id) => /noto-sans-sc\/(?:400|700|900)\.css/.test(id) ? { code: code.replace(/, url\([^)]*\.woff\) format\('woff'\)/g, ''), map: null } : null }

// This build serves the Windows version and, for the cloud, the QQ picture page only: the cloud site is built
// from vite.web.config.js, and scripts/cloud/build_frontend.py writes its index.html.
const cloud = process.env.VITE_SERVICE_MODE === 'cloud'

export default defineConfig({
  plugins: [sheetFont, vue(), offlineOCR, { name: 'build-provenance', generateBundle() {
    this.emitFile({ type: 'asset', fileName: 'build-info.json', source: JSON.stringify(version) + '\n' })
  } }],
  // The picture page takes fonts from its own address only, so none may be written into its styles.
  build: { assetsInlineLimit: file => /@fontsource[\\/](?:noto-sans-sc|barlow-condensed)[\\/]/.test(file) ? false : undefined, rolldownOptions: {
    input: { ...(!cloud && { main: fileURLToPath(new URL('./index.html', import.meta.url)) }), renderB: fileURLToPath(new URL('./render-b.html', import.meta.url)) },
    // Vue changes only with a dependency bump, so it gets its own long-lived chunk instead of riding in
    // whichever app chunk Rolldown shares first. Game pages keep the automatic split.
    output: { codeSplitting: { groups: [{ name: 'vendor-vue', test: /node_modules[\\/](@vue|vue)[\\/]/ }] } },
  } },
  define: { __LOCAL_GAME_ICONS__: JSON.stringify(localGameIcons) },
  // Vite 8 默认只绑 IPv6 [::1]，浏览器 localhost 走 IPv4 会拒连——固定 IPv4 回环。
  // 端口也固定：后端只放行 5173/8010 来源，换成 5174 时所有写请求都会 403。
  server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8010' } },
})
