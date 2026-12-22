import { createApp } from 'vue'
import './style.css'
import App from './App.vue'

createApp(App).mount('#app')
if (import.meta.env.PROD && 'serviceWorker' in navigator && window.isSecureContext) {
  navigator.serviceWorker.register('/game-assets.js').catch(() => {})
}
