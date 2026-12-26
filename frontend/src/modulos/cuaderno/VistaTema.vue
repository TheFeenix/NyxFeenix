<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { ErrorApi } from '@/api/cliente'
import type { Apunte } from '@/api/tipos'
import EditorApunte from '@/modulos/cuaderno/EditorApunte.vue'
import VistaActividades from '@/modulos/practica/VistaActividades.vue'
import { useApuntesStore } from '@/stores/apuntes'
import { useTemasStore } from '@/stores/temas'

const route = useRoute()
const temasStore = useTemasStore()
const apuntesStore = useApuntesStore()

const temaId = computed(() => Number(route.params.id))
const tema = computed(() => temasStore.temas.find((item) => item.id === temaId.value) ?? null)

const titulo = ref('')
const contenido = ref('')
const error = ref('')
const seleccionado = ref<Apunte | null>(null)

async function cargar(): Promise<void> {
  if (temasStore.temas.length === 0) {
    await temasStore.cargarTemas()
  }
  await apuntesStore.cargarApuntesPorTema(temaId.value)
  seleccionado.value = null
}

onMounted(cargar)
watch(temaId, cargar)

async function crearApunte(): Promise<void> {
  error.value = ''
  try {
    const creado = await apuntesStore.crearApunte({
      tema: temaId.value,
      titulo: titulo.value,
      contenido: contenido.value,
    })
    titulo.value = ''
    contenido.value = ''
    seleccionado.value = creado
  } catch (err) {
    error.value = err instanceof ErrorApi ? err.detalle : 'No se pudo crear el apunte.'
  }
}

function alActualizar(actualizado: Apunte): void {
  seleccionado.value = actualizado
}
</script>

<template>
  <main class="page-shell">
    <RouterLink to="/temas" class="breadcrumb">← Volver a temas</RouterLink>
    <div class="page-header">
      <div>
        <h1 class="page-title">{{ tema ? tema.nombre : `Tema ${temaId}` }}</h1>
        <p v-if="tema && tema.objetivo" class="page-subtitle">{{ tema.objetivo }}</p>
      </div>
      <span v-if="tema" class="badge badge-primary">
        Retencion deseada {{ tema.retencion_deseada }}
      </span>
    </div>

    <div class="stack">
      <div class="layout-split">
        <section class="card stack">
          <h2 class="section-title" style="margin: 0">Apuntes</h2>

          <ul v-if="apuntesStore.apuntes.length > 0" class="list-clean stack-sm">
            <li v-for="apunte in apuntesStore.apuntes" :key="apunte.id">
              <button
                type="button"
                class="note-item"
                :class="{ 'note-item-active': seleccionado?.id === apunte.id }"
                @click="seleccionado = apunte"
              >
                <span>{{ apunte.titulo }}</span>
                <span class="badge">v{{ apunte.version }}</span>
              </button>
            </li>
          </ul>
          <p v-else-if="!apuntesStore.cargando" class="muted">No hay apuntes en este tema.</p>

          <hr class="divider" />

          <form class="stack-sm" @submit.prevent="crearApunte">
            <h3 style="margin: 0; font-size: 0.96rem">Nuevo apunte</h3>
            <div class="field">
              <label for="nuevo-apunte-titulo">Titulo</label>
              <input id="nuevo-apunte-titulo" v-model="titulo" class="input" type="text" required />
            </div>
            <div class="field">
              <label for="nuevo-apunte-contenido">Contenido</label>
              <textarea id="nuevo-apunte-contenido" v-model="contenido" class="textarea" rows="3" />
            </div>
            <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
            <button type="submit" class="btn btn-primary">Crear apunte</button>
          </form>
        </section>

        <div>
          <EditorApunte v-if="seleccionado" :apunte="seleccionado" @actualizado="alActualizar" />
          <div v-else class="card empty-state">
            Selecciona un apunte de la lista para editarlo o crea uno nuevo.
          </div>
        </div>
      </div>

      <VistaActividades :tema-id="temaId" :apuntes="apuntesStore.apuntes" />
    </div>
  </main>
</template>
