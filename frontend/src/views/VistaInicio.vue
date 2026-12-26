<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { listarColaLocal } from '@/local/operaciones'
import { estadoSync } from '@/sincronizacion/sincronizador'
import { useTemasStore } from '@/stores/temas'

const temasStore = useTemasStore()
const enCola = ref(0)

onMounted(async () => {
  const cola = await listarColaLocal()
  enCola.value = cola.length
  if (temasStore.temas.length === 0) {
    try {
      await temasStore.cargarTemas()
    } catch {
      return
    }
  }
})

const temasActivos = computed(() => temasStore.temas.filter((t) => !t.archivado).length)
</script>

<template>
  <main class="page-shell">
    <div class="page-header">
      <div>
        <h1 class="page-title">Sistema de aprendizaje</h1>
        <p class="page-subtitle">
          Repaso espaciado con almacenamiento local y sincronizacion segura.
        </p>
      </div>
      <RouterLink to="/repaso" class="btn btn-primary">Iniciar repaso</RouterLink>
    </div>

    <div class="grid-3" style="margin-bottom: 1.5rem">
      <div class="kpi-card">
        <div class="kpi-label">En cola local</div>
        <div class="kpi-value">{{ enCola }}</div>
        <div class="kpi-hint">Actividades listas para repasar</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Temas activos</div>
        <div class="kpi-value">{{ temasActivos }}</div>
        <div class="kpi-hint">Areas de estudio en curso</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Total enviado</div>
        <div class="kpi-value">{{ estadoSync.totalEnviados }}</div>
        <div class="kpi-hint">
          {{ estadoSync.pendientes > 0 ? `${estadoSync.pendientes} pendientes` : 'Todo sincronizado' }}
        </div>
      </div>
    </div>

    <div class="grid-2">
      <RouterLink to="/repaso" class="card-link">
        <span class="card-link-title">Sesion de repaso</span>
        <p class="card-link-desc">
          Practica tus tarjetas vencidas y nuevas sin conexion con atajos de teclado.
        </p>
        <span class="card-link-meta">Abrir repaso →</span>
      </RouterLink>

      <RouterLink to="/temas" class="card-link">
        <span class="card-link-title">Temas, apuntes y actividades</span>
        <p class="card-link-desc">
          Organiza tus temas, edita apuntes versionados y crea preguntas manuales.
        </p>
        <span class="card-link-meta">Gestionar temas →</span>
      </RouterLink>

      <RouterLink to="/metricas" class="card-link">
        <span class="card-link-title">Metricas de retencion</span>
        <p class="card-link-desc">
          Consulta tu retencion diferida a 1, 7 y 30 dias, calibracion y errores recurrentes.
        </p>
        <span class="card-link-meta">Ver metricas →</span>
      </RouterLink>

      <RouterLink to="/ajustes" class="card-link">
        <span class="card-link-title">Ajustes y datos</span>
        <p class="card-link-desc">
          Ajusta el tamano de lectura, exporta tu historial en JSON o cierra sesion.
        </p>
        <span class="card-link-meta">Ir a ajustes →</span>
      </RouterLink>
    </div>
  </main>
</template>
