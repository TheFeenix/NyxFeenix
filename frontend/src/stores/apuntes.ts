import { ref } from 'vue'
import { defineStore } from 'pinia'

import { solicitar } from '@/api/cliente'
import type { Apunte, RespuestaPaginada } from '@/api/tipos'

export interface DatosNuevoApunte {
  tema: number
  titulo: string
  contenido: string
  privado?: boolean
}

export interface DatosActualizarApunte {
  version_base: number
  titulo?: string
  contenido?: string
  privado?: boolean
}

export const useApuntesStore = defineStore('apuntes', () => {
  const apuntes = ref<Apunte[]>([])
  const cargando = ref(false)

  async function cargarApuntesPorTema(temaId: number): Promise<void> {
    cargando.value = true
    try {
      const datos = await solicitar<RespuestaPaginada<Apunte>>(`/api/apuntes/?tema=${temaId}`)
      apuntes.value = datos.results
    } finally {
      cargando.value = false
    }
  }

  async function crearApunte(entrada: DatosNuevoApunte): Promise<Apunte> {
    const creado = await solicitar<Apunte>('/api/apuntes/', {
      method: 'POST',
      body: JSON.stringify(entrada),
    })
    apuntes.value.unshift(creado)
    return creado
  }

  async function actualizarApunte(id: number, entrada: DatosActualizarApunte): Promise<Apunte> {
    const actualizado = await solicitar<Apunte>(`/api/apuntes/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(entrada),
    })
    apuntes.value = apuntes.value.map((apunte) => (apunte.id === id ? actualizado : apunte))
    return actualizado
  }

  return {
    apuntes,
    cargando,
    cargarApuntesPorTema,
    crearApunte,
    actualizarApunte,
  }
})
