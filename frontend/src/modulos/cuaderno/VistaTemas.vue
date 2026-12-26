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
  <main>
    <h1>Temas</h1>
    <form @submit.prevent="crear">
      <div>
        <label for="tema-nombre">Nombre</label>
        <input id="tema-nombre" v-model="nombre" type="text" required />
      </div>
      <div>
        <label for="tema-objetivo">Objetivo</label>
        <textarea id="tema-objetivo" v-model="objetivo" rows="2" />
      </div>
      <div>
        <label for="tema-fecha">Fecha objetivo</label>
        <input id="tema-fecha" v-model="fechaObjetivo" type="date" />
      </div>
      <div>
        <label for="tema-retencion">Retencion deseada</label>
        <input
          id="tema-retencion"
          v-model="retencionDeseada"
          type="number"
          min="0.70"
          max="0.99"
          step="0.01"
        />
      </div>
      <p v-if="error" role="alert">{{ error }}</p>
      <button type="submit">Crear tema</button>
    </form>

    <ul v-if="temasStore.temas.length > 0">
      <li v-for="tema in temasStore.temas" :key="tema.id">
        <RouterLink :to="`/temas/${tema.id}`">{{ tema.nombre }}</RouterLink>
        <span> ({{ tema.retencion_deseada }})</span>
        <span v-if="tema.archivado"> [archivado]</span>
        <button type="button" @click="alternarArchivado(tema.id, tema.archivado)">
          {{ tema.archivado ? 'Desarchivar' : 'Archivar' }}
        </button>
      </li>
    </ul>
    <p v-else-if="!temasStore.cargando">No hay temas registrados.</p>
  </main>
</template>
