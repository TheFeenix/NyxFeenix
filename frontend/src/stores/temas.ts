import { ref } from 'vue'
import { defineStore } from 'pinia'

import { solicitar } from '@/api/cliente'
import type { RespuestaPaginada, Tema } from '@/api/tipos'

export interface DatosNuevoTema {
  nombre: string
  objetivo: string
  fecha_objetivo: string | null
  retencion_deseada: string
}

export const useTemasStore = defineStore('temas', () => {
  const temas = ref<Tema[]>([])
  const cargando = ref(false)

  async function cargarTemas(): Promise<void> {
    cargando.value = true
    try {
      const datos = await solicitar<RespuestaPaginada<Tema>>('/api/temas/')
      temas.value = datos.results
    } finally {
      cargando.value = false
    }
  }

  async function crearTema(entrada: DatosNuevoTema): Promise<Tema> {
    const creado = await solicitar<Tema>('/api/temas/', {
      method: 'POST',
      body: JSON.stringify(entrada),
    })
    temas.value.push(creado)
    return creado
  }

  async function actualizarArchivado(id: number, archivado: boolean): Promise<Tema> {
    const actualizado = await solicitar<Tema>(`/api/temas/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify({ archivado }),
    })
    temas.value = temas.value.map((tema) => (tema.id === id ? actualizado : tema))
    return actualizado
  }

  return {
    temas,
    cargando,
    cargarTemas,
    crearTema,
    actualizarArchivado,
  }
})
