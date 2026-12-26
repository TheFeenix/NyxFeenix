import { ref } from 'vue'
import { defineStore } from 'pinia'

import { ErrorApi, solicitar } from '@/api/cliente'
import type { Apunte, RespuestaPaginada } from '@/api/tipos'
import {
  eliminarApuntePendiente,
  guardarApuntePendiente,
  listarApuntesPendientes,
} from '@/local/operaciones'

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
    try {
      const actualizado = await solicitar<Apunte>(`/api/apuntes/${id}/`, {
        method: 'PATCH',
        body: JSON.stringify(entrada),
      })
      apuntes.value = apuntes.value.map((apunte) => (apunte.id === id ? actualizado : apunte))
      await eliminarApuntePendiente(id)
      return actualizado
    } catch (error) {
      if (!(error instanceof ErrorApi)) {
        await guardarApuntePendiente({
          apunte_id: id,
          titulo: entrada.titulo ?? '',
          contenido: entrada.contenido ?? '',
          version_base: entrada.version_base,
        })
      }
      throw error
    }
  }

  async function obtenerConflictoPendiente(id: number) {
    const pendientes = await listarApuntesPendientes()
    return pendientes.find((item) => item.apunte_id === id && item.conflicto !== null) ?? null
  }

  return {
    apuntes,
    cargando,
    cargarApuntesPorTema,
    crearApunte,
    actualizarApunte,
    obtenerConflictoPendiente,
  }
})
