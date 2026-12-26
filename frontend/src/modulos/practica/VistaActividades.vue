<script setup lang="ts">
import { onMounted, watch } from 'vue'

import type { Apunte, EstadoActividad } from '@/api/tipos'
import FormularioActividad from '@/modulos/practica/FormularioActividad.vue'
import { useActividadesStore } from '@/stores/actividades'

const props = defineProps<{
  temaId: number
  apuntes: Apunte[]
}>()

const actividadesStore = useActividadesStore()

async function cargar(): Promise<void> {
  await actividadesStore.cargarActividadesPorTema(props.temaId)
}

onMounted(cargar)
watch(() => props.temaId, cargar)

async function alternarEstado(id: number, actual: EstadoActividad): Promise<void> {
  const nuevo: EstadoActividad = actual === 'archivada' ? 'aprobada' : 'archivada'
  await actividadesStore.cambiarEstado(id, nuevo)
}
</script>

<template>
  <section>
    <h2>Actividades</h2>
    <FormularioActividad :tema-id="props.temaId" :apuntes="props.apuntes" />
    <ul v-if="actividadesStore.actividades.length > 0">
      <li v-for="actividad in actividadesStore.actividades" :key="actividad.id">
        <span>[{{ actividad.tipo }}] {{ actividad.enunciado }}</span>
        <span> ({{ actividad.estado }})</span>
        <button type="button" @click="alternarEstado(actividad.id, actividad.estado)">
          {{ actividad.estado === 'archivada' ? 'Reactivar' : 'Archivar' }}
        </button>
      </li>
    </ul>
    <p v-else-if="!actividadesStore.cargando">No hay actividades para este tema.</p>
  </section>
</template>
