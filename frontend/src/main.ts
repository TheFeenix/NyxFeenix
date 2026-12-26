import './estilos/base.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { registrarManejador403 } from './api/cliente'
import { sincronizarAhora } from './sincronizacion/sincronizador'
import { useSesionStore } from './stores/sesion'

const tamanoGuardado = Number(localStorage.getItem('tamano_texto_px'))
if (tamanoGuardado >= 14 && tamanoGuardado <= 24) {
  document.documentElement.style.setProperty('--tamano-texto', `${tamanoGuardado}px`)
}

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

window.addEventListener('online', () => {
  const sesion = useSesionStore()
  if (sesion.autenticado) {
    void sincronizarAhora()
  }
})

app.mount('#app')
void (async () => {
  const sesion = useSesionStore()
  try {
    await sesion.cargarSesion()
    if (sesion.autenticado) {
      await sincronizarAhora()
    }
  } catch {
    return
  }
})()
