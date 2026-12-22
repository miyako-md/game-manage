import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { fileURLToPath } from 'node:url'
import { usedIcons } from './used-icons.js'

const at = path => fileURLToPath(new URL(path, import.meta.url))

// The redesigned cloud site. It is built after vite.config.js, into the same dist: that build owns the
// folder, public/, the OCR files and build-info.json, and this one only adds next.html and assets/web-*.
// Two builds in turn also keep the peak memory at the larger of the two instead of their sum.
export default defineConfig({
  plugins: [vue(), tailwindcss(), usedIcons(at('./node_modules/@lucide/vue/dist/esm/lucide-vue.mjs'))],
  resolve: { alias: { '@lucide/vue/dist': at('./node_modules/@lucide/vue/dist'), '@': at('./src/web') } },
  build: {
    emptyOutDir: false, copyPublicDir: false,
    rolldownOptions: {
      input: { next: at('./next.html') },
      // Flat in assets/: the server caches that folder for good, and the installed updater keeps the
      // previous release's files from it for tabs that are still open.
      output: { entryFileNames: 'assets/web-[name]-[hash].js', chunkFileNames: 'assets/web-[name]-[hash].js', assetFileNames: 'assets/web-[name]-[hash][extname]' },
    },
  },
  // The backend accepts writes from this origin only (see vite.config.js). Open /next.html.
  server: { host: '127.0.0.1', port: 5173, strictPort: true, proxy: { '/api': 'http://127.0.0.1:8010' } },
})
