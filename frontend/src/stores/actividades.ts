import { ref } from 'vue'
import { defineStore } from 'pinia'

import { solicitar } from '@/api/cliente'
import type {
  Actividad,
  EstadoActividad,
  RespuestaPaginada,
  TipoActividad,
} from '@/api/tipos'

export interface DatosNuevaActividad {
  tema: number
  tipo: TipoActividad
  enunciado: string
  respuesta_esperada: string
  criterios?: string
  apunte_origen?: number | null
}

export const useActividadesStore = defineStore('actividades', () => {
  const actividades = ref<Actividad[]>([])
  const cargando = ref(false)

  async function cargarActividadesPorTema(temaId: number): Promise<void> {
    cargando.value = true
    try {
      const datos = await solicitar<RespuestaPaginada<Actividad>>(
        `/api/actividades/?tema=${temaId}`,
      )
      actividades.value = datos.results
    } finally {
      cargando.value = false
    }
  }

  async function crearActividad(entrada: DatosNuevaActividad): Promise<Actividad> {
    const creada = await solicitar<Actividad>('/api/actividades/', {
      method: 'POST',
      body: JSON.stringify(entrada),
    })
    actividades.value.push(creada)
    return creada
  }

  async function cambiarEstado(id: number, estado: EstadoActividad): Promise<Actividad> {
    const actualizada = await solicitar<Actividad>(`/api/actividades/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify({ estado }),
    })
    actividades.value = actividades.value.map((item) => (item.id === id ? actualizada : item))
    return actualizada
  }

  return {
    actividades,
    cargando,
    cargarActividadesPorTema,
    crearActividad,
    cambiarEstado,
  }
})
