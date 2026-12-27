import '@fontsource/dela-gothic-one/cyrillic.css'
import '@fontsource/dela-gothic-one/latin.css'
import '@fontsource-variable/golos-text'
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
