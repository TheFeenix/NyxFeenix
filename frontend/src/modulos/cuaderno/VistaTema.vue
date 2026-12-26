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
  <main>
    <p><RouterLink to="/temas">Volver a temas</RouterLink></p>
    <h1 v-if="tema">{{ tema.nombre }}</h1>
    <h1 v-else>Tema {{ temaId }}</h1>
    <p v-if="tema && tema.objetivo">{{ tema.objetivo }}</p>

    <section>
      <h2>Apuntes</h2>
      <form @submit.prevent="crearApunte">
        <div>
          <label for="nuevo-apunte-titulo">Titulo</label>
          <input id="nuevo-apunte-titulo" v-model="titulo" type="text" required />
        </div>
        <div>
          <label for="nuevo-apunte-contenido">Contenido</label>
          <textarea id="nuevo-apunte-contenido" v-model="contenido" rows="4" />
        </div>
        <p v-if="error" role="alert">{{ error }}</p>
        <button type="submit">Crear apunte</button>
      </form>

      <ul v-if="apuntesStore.apuntes.length > 0">
        <li v-for="apunte in apuntesStore.apuntes" :key="apunte.id">
          <button type="button" @click="seleccionado = apunte">
            {{ apunte.titulo }} (v{{ apunte.version }})
          </button>
        </li>
      </ul>
      <p v-else-if="!apuntesStore.cargando">No hay apuntes en este tema.</p>

      <EditorApunte v-if="seleccionado" :apunte="seleccionado" @actualizado="alActualizar" />
    </section>

    <VistaActividades :tema-id="temaId" :apuntes="apuntesStore.apuntes" />
  </main>
</template>
