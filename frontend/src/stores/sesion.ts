import { ref } from 'vue'
import { defineStore } from 'pinia'

import { leerCookie, solicitar } from '@/api/cliente'
import type { RespuestaSesion } from '@/api/tipos'

export const useSesionStore = defineStore('sesion', () => {
  const autenticado = ref(false)
  const usuario = ref<string | null>(null)
  const inicializado = ref(false)

  async function asegurarCsrf(): Promise<void> {
    if (leerCookie('csrftoken') === null) {
      await solicitar('/api/sesion/csrf/')
    }
  }

  async function cargarSesion(): Promise<void> {
    await asegurarCsrf()
    const datos = await solicitar<RespuestaSesion>('/api/sesion/')
    autenticado.value = datos.autenticado
    usuario.value = datos.usuario
    inicializado.value = true
  }

  async function iniciarSesion(nombreUsuario: string, clave: string): Promise<void> {
    await asegurarCsrf()
    const datos = await solicitar<RespuestaSesion>('/api/sesion/login/', {
      method: 'POST',
      body: JSON.stringify({ usuario: nombreUsuario, clave }),
    })
    autenticado.value = datos.autenticado
    usuario.value = datos.usuario
    inicializado.value = true
  }

  async function cerrarSesion(): Promise<void> {
    await solicitar<RespuestaSesion>('/api/sesion/logout/', {
      method: 'POST',
    })
    autenticado.value = false
    usuario.value = null
    inicializado.value = true
  }

  function marcarSinSesion(): void {
    autenticado.value = false
    usuario.value = null
    inicializado.value = true
  }

  return {
    autenticado,
    usuario,
    inicializado,
    asegurarCsrf,
    cargarSesion,
    iniciarSesion,
    cerrarSesion,
    marcarSinSesion,
  }
})
