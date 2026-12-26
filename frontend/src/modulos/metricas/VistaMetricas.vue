<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { ErrorApi } from '@/api/cliente'
import { useMetricasStore } from '@/stores/metricas'
import { useTemasStore } from '@/stores/temas'

const metricasStore = useMetricasStore()
const temasStore = useTemasStore()

const temaSeleccionado = ref('')
const error = ref('')

async function cargar(): Promise<void> {
  error.value = ''
  try {
    const temaId = temaSeleccionado.value ? Number(temaSeleccionado.value) : null
    await metricasStore.cargarResumen(temaId)
  } catch (err) {
    error.value = err instanceof ErrorApi ? err.detalle : 'No se pudieron cargar las metricas.'
  }
}

onMounted(async () => {
  try {
    await temasStore.cargarTemas()
  } catch {
    temasStore.temas = []
  }
  await cargar()
})

function formatearPorcentaje(valor: number): string {
  return `${Math.round(valor * 100)}%`
}
</script>

<template>
  <main>
    <h1>Metricas</h1>
    <div>
      <label for="metricas-tema">Filtrar por tema</label>
      <select id="metricas-tema" v-model="temaSeleccionado" @change="cargar">
        <option value="">Todos los temas</option>
        <option v-for="tema in temasStore.temas" :key="tema.id" :value="String(tema.id)">
          {{ tema.nombre }}
        </option>
      </select>
    </div>

    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="metricasStore.cargando">Cargando metricas...</p>

    <template v-else-if="metricasStore.resumen">
      <section>
        <h2>Retencion diferida</h2>
        <table>
          <thead>
            <tr>
              <th>Intervalo</th>
              <th>Tasa</th>
              <th>Casos</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="[dias, datos] in Object.entries(metricasStore.resumen.retencion_diferida)"
              :key="dias"
            >
              <td>{{ dias }} dias</td>
              <td>{{ formatearPorcentaje(datos.tasa) }}</td>
              <td>{{ datos.casos }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section>
        <h2>Calibracion</h2>
        <table>
          <thead>
            <tr>
              <th>Confianza previa</th>
              <th>Tasa</th>
              <th>Casos</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="[nivel, datos] in Object.entries(metricasStore.resumen.calibracion)"
              :key="nivel"
            >
              <td>{{ nivel }}</td>
              <td>{{ formatearPorcentaje(datos.tasa) }}</td>
              <td>{{ datos.casos }}</td>
            </tr>
          </tbody>
        </table>
      </section>

      <section>
        <h2>Errores recurrentes</h2>
        <ul v-if="metricasStore.resumen.errores_recurrentes.length > 0">
          <li
            v-for="item in metricasStore.resumen.errores_recurrentes"
            :key="item.actividad_id"
          >
            <strong>{{ item.enunciado }}</strong>:
            <span
              v-for="[tipo, cantidad] in Object.entries(item.conteos)"
              :key="tipo"
            >
              {{ tipo }} ({{ cantidad }})
            </span>
          </li>
        </ul>
        <p v-else>Sin errores recurrentes registrados.</p>
      </section>
    </template>
  </main>
</template>
