import { createApp } from 'vue'
import '@fontsource-variable/geist'
import './motion.css'
import './style.css'
import './floating-navigation.css'
import './archive.css'
import App from './LocalApp.vue'
import { installIconMotion } from './icon-motion.js'

createApp(App).mount('#app')
if (import.meta.env.PROD && 'serviceWorker' in navigator && window.isSecureContext) {
  navigator.serviceWorker.register('/game-assets.js').catch(() => {})
}

const iconMotion = installIconMotion(document)
if (import.meta.hot) import.meta.hot.dispose(() => iconMotion.destroy())
