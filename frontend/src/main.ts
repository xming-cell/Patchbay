import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import { bootstrapLocalToken } from './api/profiles'
import router from './router'
import './styles/tokens.css'

bootstrapLocalToken()

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
