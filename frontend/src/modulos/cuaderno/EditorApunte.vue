<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

import { ErrorApi } from '@/api/cliente'
import type { Apunte } from '@/api/tipos'
import { eliminarApuntePendiente } from '@/local/operaciones'
import {
  estadoUsarServidor,
  extraerConflictoApunte,
  payloadConservarMia,
  type EstadoConflictoApunte,
} from '@/modulos/cuaderno/conflicto'
import { useApuntesStore } from '@/stores/apuntes'

const props = defineProps<{
  apunte: Apunte
}>()

const emit = defineEmits<{
  actualizado: [apunte: Apunte]
}>()

const apuntesStore = useApuntesStore()

const titulo = ref(props.apunte.titulo)
const contenido = ref(props.apunte.contenido)
const versionBase = ref(props.apunte.version)
const mensaje = ref('')
const error = ref('')
const guardando = ref(false)
const conflicto = ref<EstadoConflictoApunte | null>(null)

async function cargarConflictoSync(apunteId: number): Promise<void> {
  const pendiente = await apuntesStore.obtenerConflictoPendiente(apunteId)
  if (pendiente && pendiente.conflicto !== null) {
    conflicto.value = {
      tituloLocal: pendiente.titulo,
      contenidoLocal: pendiente.contenido,
      actual: pendiente.conflicto,
    }
  }
}

onMounted(async () => {
  await cargarConflictoSync(props.apunte.id)
})

watch(
  () => props.apunte,
  async (nuevo) => {
    titulo.value = nuevo.titulo
    contenido.value = nuevo.contenido
    versionBase.value = nuevo.version
    conflicto.value = null
    mensaje.value = ''
    error.value = ''
    await cargarConflictoSync(nuevo.id)
  },
)

async function guardar(payload?: {
  version_base: number
  titulo: string
  contenido: string
}): Promise<void> {
  error.value = ''
  mensaje.value = ''
  guardando.value = true
  const datos = payload ?? {
    version_base: versionBase.value,
    titulo: titulo.value,
    contenido: contenido.value,
  }
  try {
    const actualizado = await apuntesStore.actualizarApunte(props.apunte.id, datos)
    titulo.value = actualizado.titulo
    contenido.value = actualizado.contenido
    versionBase.value = actualizado.version
    conflicto.value = null
    mensaje.value = `Guardado (version ${actualizado.version})`
    emit('actualizado', actualizado)
  } catch (err) {
    const detectado = extraerConflictoApunte(err, datos.titulo, datos.contenido)
    if (detectado !== null) {
      conflicto.value = detectado
    } else if (err instanceof ErrorApi) {
      error.value = err.detalle
    } else {
      mensaje.value = 'Sin conexion. Edicion guardada localmente para sincronizar.'
    }
  } finally {
    guardando.value = false
  }
}

async function conservarMia(): Promise<void> {
  if (conflicto.value === null) {
    return
  }
  await guardar(payloadConservarMia(conflicto.value))
}

async function usarServidor(): Promise<void> {
  if (conflicto.value === null) {
    return
  }
  const estado = estadoUsarServidor(conflicto.value)
  titulo.value = estado.titulo
  contenido.value = estado.contenido
  versionBase.value = estado.versionBase
  conflicto.value = null
  await eliminarApuntePendiente(props.apunte.id)
  mensaje.value = `Actualizado a version ${estado.versionBase} del servidor.`
}
</script>

<template>
  <section class="card stack">
    <div class="row-between">
      <h3 class="section-title" style="margin: 0">Editor de apunte</h3>
      <span class="badge badge-primary">Version {{ versionBase }}</span>
    </div>

    <form class="stack" @submit.prevent="guardar()">
      <div class="field">
        <label :for="`apunte-titulo-${props.apunte.id}`">Titulo</label>
        <input
          :id="`apunte-titulo-${props.apunte.id}`"
          v-model="titulo"
          class="input"
          type="text"
          required
        />
      </div>
      <div class="field">
        <label :for="`apunte-contenido-${props.apunte.id}`">Contenido</label>
        <textarea
          :id="`apunte-contenido-${props.apunte.id}`"
          v-model="contenido"
          class="textarea"
          rows="10"
        />
      </div>
      <div class="row">
        <button type="submit" class="btn btn-primary" :disabled="guardando">
          {{ guardando ? 'Guardando...' : 'Guardar cambios' }}
        </button>
      </div>
    </form>

    <p v-if="mensaje" class="alert alert-ok" role="status">{{ mensaje }}</p>
    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>

    <div v-if="conflicto" class="alert alert-warn stack" role="alert">
      <h4 style="margin: 0">Conflicto de version detectado</h4>
      <div class="grid-2">
        <div class="diff-box">
          <strong>Tu version</strong>
          <pre>{{ conflicto.contenidoLocal }}</pre>
        </div>
        <div class="diff-box">
          <strong>Servidor (v{{ conflicto.actual.version }})</strong>
          <pre>{{ conflicto.actual.contenido }}</pre>
        </div>
      </div>
      <div class="row">
        <button
          type="button"
          class="btn btn-primary btn-sm"
          :disabled="guardando"
          @click="conservarMia"
        >
          Conservar la mia
        </button>
        <button
          type="button"
          class="btn btn-secondary btn-sm"
          :disabled="guardando"
          @click="usarServidor"
        >
          Usar la del servidor
        </button>
      </div>
    </div>
  </section>
</template>
