import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { registrarManejador403 } from './api/cliente'
import { useSesionStore } from './stores/sesion'

const app = createApp(App)

app.use(createPinia())
app.use(router)

registrarManejador403(() => {
  const sesion = useSesionStore()
  sesion.marcarSinSesion()
  if (router.currentRoute.value.path !== '/login') {
    void router.push('/login')
  }
})

app.mount('#app')
