<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import { ErrorApi } from '@/api/cliente'
import { useTemasStore } from '@/stores/temas'

const temasStore = useTemasStore()

const nombre = ref('')
const objetivo = ref('')
const fechaObjetivo = ref('')
const retencionDeseada = ref('0.90')
const error = ref('')

onMounted(async () => {
  await temasStore.cargarTemas()
})

async function crear(): Promise<void> {
  error.value = ''
  try {
    await temasStore.crearTema({
      nombre: nombre.value,
      objetivo: objetivo.value,
      fecha_objetivo: fechaObjetivo.value || null,
      retencion_deseada: retencionDeseada.value,
    })
    nombre.value = ''
    objetivo.value = ''
    fechaObjetivo.value = ''
    retencionDeseada.value = '0.90'
  } catch (err) {
    error.value = err instanceof ErrorApi ? err.detalle : 'No se pudo crear el tema.'
  }
}

async function alternarArchivado(id: number, archivado: boolean): Promise<void> {
  await temasStore.actualizarArchivado(id, !archivado)
}
</script>

<template>
  <main class="page-shell">
    <div class="page-header">
      <div>
        <h1 class="page-title">Temas</h1>
        <p class="page-subtitle">Crea tus areas de estudio y define la retencion deseada.</p>
      </div>
    </div>

    <div class="layout-split">
      <section class="card">
        <h2 class="section-title">Nuevo tema</h2>
        <form class="stack" @submit.prevent="crear">
          <div class="field">
            <label for="tema-nombre">Nombre</label>
            <input id="tema-nombre" v-model="nombre" class="input" type="text" required />
          </div>
          <div class="field">
            <label for="tema-objetivo">Objetivo</label>
            <textarea id="tema-objetivo" v-model="objetivo" class="textarea" rows="2" />
          </div>
          <div class="grid-2">
            <div class="field">
              <label for="tema-fecha">Fecha objetivo</label>
              <input id="tema-fecha" v-model="fechaObjetivo" class="input" type="date" />
            </div>
            <div class="field">
              <label for="tema-retencion">Retencion deseada</label>
              <input
                id="tema-retencion"
                v-model="retencionDeseada"
                class="input"
                type="number"
                min="0.70"
                max="0.99"
                step="0.01"
              />
            </div>
          </div>
          <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
          <button type="submit" class="btn btn-primary">Crear tema</button>
        </form>
      </section>

      <section class="stack">
        <div v-if="temasStore.temas.length > 0" class="grid-2">
          <article v-for="tema in temasStore.temas" :key="tema.id" class="card stack-sm">
            <div class="row-between">
              <RouterLink
                :to="`/temas/${tema.id}`"
                class="card-link-title"
                style="text-decoration: none"
              >
                {{ tema.nombre }}
              </RouterLink>
              <span class="badge" :class="tema.archivado ? 'badge-warn' : 'badge-ok'">
                {{ tema.archivado ? 'Archivado' : 'Activo' }}
              </span>
            </div>
            <p v-if="tema.objetivo" class="muted">{{ tema.objetivo }}</p>
            <div class="row">
              <span class="badge badge-primary">Retencion {{ tema.retencion_deseada }}</span>
              <span v-if="tema.fecha_objetivo" class="badge">Meta {{ tema.fecha_objetivo }}</span>
            </div>
            <div class="row-between" style="margin-top: 0.35rem">
              <RouterLink :to="`/temas/${tema.id}`" class="btn btn-secondary btn-sm">
                Abrir
              </RouterLink>
              <button
                type="button"
                class="btn btn-ghost btn-sm"
                @click="alternarArchivado(tema.id, tema.archivado)"
              >
                {{ tema.archivado ? 'Desarchivar' : 'Archivar' }}
              </button>
            </div>
          </article>
        </div>
        <div v-else-if="!temasStore.cargando" class="empty-state">
          Aun no hay temas registrados. Crea el primero en el panel izquierdo.
        </div>
      </section>
    </div>
  </main>
</template>
