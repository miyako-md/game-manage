import { createApp } from 'vue'
import './style.css'
import { configureHttpClient } from '../http-client.js'
import App from './App.vue'

// This page exists in cloud deployments only; the Windows version has its own (src/LocalApp.vue).
configureHttpClient({ mode: 'cloud' })
createApp(App).mount('#app')
// After the page: titles show in the system font until it has arrived.
import('@fontsource/noto-sans-sc/900.css')
if (import.meta.env.PROD && 'serviceWorker' in navigator && window.isSecureContext) {
  navigator.serviceWorker.register('/game-assets.js').catch(() => {})
}
