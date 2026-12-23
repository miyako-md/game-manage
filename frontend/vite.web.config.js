import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { fileURLToPath } from 'node:url'
import { usedIcons } from './used-icons.js'

const at = path => fileURLToPath(new URL(path, import.meta.url))

/** `npm run dev:web -- --mode demo`: the page with invented data and no backend. Sign in as demo / demo-password. */
const demoCloud = () => ({ name: 'demo-cloud', async configureServer(server) {
  // Loaded through Vite, so edited data shows after reloading the page.
  let loaded, cloud
  server.middlewares.use('/api', async (request, response) => {
    const chunks = []
    for await (const chunk of request) chunks.push(chunk)
    let body
    try { body = JSON.parse(Buffer.concat(chunks)) } catch { /* no JSON body */ }
    const { createDemo } = await server.ssrLoadModule('/src/web/test-utils/demo.js')
    if (createDemo !== loaded) { loaded = createDemo; cloud = createDemo() }
    const answer = await cloud.handle(request.method, '/api' + request.url, body)
    response.writeHead(answer.status, { 'Content-Type': 'application/json' }).end(JSON.stringify(answer.body))
  })
} })

/** The heavy face for titles comes in about a hundred small files by character, and the browser takes the few it
    needs. The older .woff copies of each would only double the release. */
const titleFont = () => ({ name: 'title-font', enforce: 'pre', transform: (code, id) => id.includes('noto-sans-sc/900.css') ? { code: code.replace(/, url\([^)]*\.woff\) format\('woff'\)/g, ''), map: null } : null })

// The redesigned cloud site. It is built after vite.config.js, into the same dist: that build owns the
// folder, public/, the OCR files and build-info.json, and this one only adds next.html and assets/web-*.
// Two builds in turn also keep the peak memory at the larger of the two instead of their sum.
export default defineConfig(({ mode }) => ({
  plugins: [titleFont(), vue(), tailwindcss(), usedIcons(at('./node_modules/@lucide/vue/dist/esm/lucide-vue.mjs')), mode === 'demo' && demoCloud()],
  resolve: { alias: { '@lucide/vue/dist': at('./node_modules/@lucide/vue/dist'), '@': at('./src/web') } },
  build: {
    emptyOutDir: false, copyPublicDir: false,
    // The server allows fonts from its own address only, so none may be written into the styles.
    assetsInlineLimit: file => file.endsWith('.woff2') ? false : undefined,
    rolldownOptions: {
      input: { next: at('./next.html') },
      // Flat in assets/: the server caches that folder for good, and the installed updater keeps the
      // previous release's files from it for tabs that are still open.
      output: { entryFileNames: 'assets/web-[name]-[hash].js', chunkFileNames: 'assets/web-[name]-[hash].js', assetFileNames: 'assets/web-[name]-[hash][extname]' },
    },
  },
  // The backend accepts writes from this origin only (see vite.config.js). Open /next.html.
  server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8010' } },
}))
