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
  <main class="page-shell">
    <div class="page-header">
      <div>
        <h1 class="page-title">Metricas</h1>
        <p class="page-subtitle">Retencion diferida, calibracion y errores recurrentes.</p>
      </div>
      <div class="field" style="min-width: 14rem">
        <label for="metricas-tema">Filtrar por tema</label>
        <select id="metricas-tema" v-model="temaSeleccionado" class="select" @change="cargar">
          <option value="">Todos los temas</option>
          <option v-for="tema in temasStore.temas" :key="tema.id" :value="String(tema.id)">
            {{ tema.nombre }}
          </option>
        </select>
      </div>
    </div>

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <div v-else-if="metricasStore.cargando" class="card empty-state">Cargando metricas...</div>

    <div v-else-if="metricasStore.resumen" class="stack">
      <div class="grid-3">
        <div
          v-for="[dias, datos] in Object.entries(metricasStore.resumen.retencion_diferida)"
          :key="dias"
          class="kpi-card"
        >
          <div class="kpi-label">Retencion >= {{ dias }} dias</div>
          <div class="kpi-value">{{ formatearPorcentaje(datos.tasa) }}</div>
          <div class="kpi-hint">{{ datos.casos }} casos evaluados</div>
        </div>
      </div>

      <div class="grid-2">
        <section class="card">
          <h2 class="section-title">Retencion diferida</h2>
          <div class="table-wrap">
            <table class="table">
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
          </div>
        </section>

        <section class="card">
          <h2 class="section-title">Calibracion</h2>
          <div class="table-wrap">
            <table class="table">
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
                  <td>Nivel {{ nivel }}</td>
                  <td>{{ formatearPorcentaje(datos.tasa) }}</td>
                  <td>{{ datos.casos }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <section class="card">
        <h2 class="section-title">Errores recurrentes</h2>
        <ul
          v-if="metricasStore.resumen.errores_recurrentes.length > 0"
          class="list-clean stack-sm"
        >
          <li
            v-for="item in metricasStore.resumen.errores_recurrentes"
            :key="item.actividad_id"
            class="diff-box row-between"
          >
            <strong>{{ item.enunciado }}</strong>
            <div class="row">
              <span
                v-for="[tipo, cantidad] in Object.entries(item.conteos)"
                :key="tipo"
                class="badge badge-danger"
              >
                {{ tipo }}: {{ cantidad }}
              </span>
            </div>
          </li>
        </ul>
        <div v-else class="empty-state">Sin errores recurrentes registrados.</div>
      </section>
    </div>
  </main>
</template>
