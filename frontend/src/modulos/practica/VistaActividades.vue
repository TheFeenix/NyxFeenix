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
  <section class="card stack">
    <div class="row-between">
      <h2 class="section-title" style="margin: 0">Actividades</h2>
      <span class="badge">{{ actividadesStore.actividades.length }} registradas</span>
    </div>

    <FormularioActividad :tema-id="props.temaId" :apuntes="props.apuntes" />

    <hr class="divider" />

    <ul v-if="actividadesStore.actividades.length > 0" class="list-clean stack-sm">
      <li
        v-for="actividad in actividadesStore.actividades"
        :key="actividad.id"
        class="diff-box row-between"
      >
        <div class="stack-sm">
          <div class="row">
            <span class="badge badge-primary">{{ actividad.tipo }}</span>
            <span
              class="badge"
              :class="actividad.estado === 'archivada' ? 'badge-warn' : 'badge-ok'"
            >
              {{ actividad.estado }}
            </span>
          </div>
          <strong>{{ actividad.enunciado }}</strong>
        </div>
        <button
          type="button"
          class="btn btn-secondary btn-sm"
          @click="alternarEstado(actividad.id, actividad.estado)"
        >
          {{ actividad.estado === 'archivada' ? 'Reactivar' : 'Archivar' }}
        </button>
      </li>
    </ul>
    <div v-else-if="!actividadesStore.cargando" class="empty-state">
      No hay actividades para este tema.
    </div>
  </section>
</template>
