import { ref } from 'vue'
import { defineStore } from 'pinia'

import { solicitar } from '@/api/cliente'
import type { ResumenMetricas } from '@/api/tipos'

export const useMetricasStore = defineStore('metricas', () => {
  const resumen = ref<ResumenMetricas | null>(null)
  const cargando = ref(false)

  async function cargarResumen(temaId?: number | null): Promise<void> {
    cargando.value = true
    try {
      const ruta =
        temaId !== undefined && temaId !== null
          ? `/api/metricas/resumen/?tema=${temaId}`
          : '/api/metricas/resumen/'
      resumen.value = await solicitar<ResumenMetricas>(ruta)
    } finally {
      cargando.value = false
    }
  }

  return {
    resumen,
    cargando,
    cargarResumen,
  }
})
