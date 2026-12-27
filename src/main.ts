import '@fontsource/vollkorn/cyrillic-900.css'
import '@fontsource/vollkorn/latin-900.css'
import '@fontsource-variable/commissioner'
import './index.css'
import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import { vReveal } from '@/directives/reveal'
import { vSoftLoad } from '@/directives/softLoad'

const app = createApp(App)

app.use(createPinia())
app.directive('reveal', vReveal)
app.directive('soft-load', vSoftLoad)

app.mount('#app')
