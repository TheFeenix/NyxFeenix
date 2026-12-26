<script setup lang="ts">
import { ref, watch } from 'vue'

import { ErrorApi } from '@/api/cliente'
import type { Apunte } from '@/api/tipos'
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

watch(
  () => props.apunte,
  (nuevo) => {
    titulo.value = nuevo.titulo
    contenido.value = nuevo.contenido
    versionBase.value = nuevo.version
    conflicto.value = null
    mensaje.value = ''
    error.value = ''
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
      error.value = 'No se pudo guardar el apunte.'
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

function usarServidor(): void {
  if (conflicto.value === null) {
    return
  }
  const estado = estadoUsarServidor(conflicto.value)
  titulo.value = estado.titulo
  contenido.value = estado.contenido
  versionBase.value = estado.versionBase
  conflicto.value = null
  mensaje.value = `Actualizado a version ${estado.versionBase} del servidor.`
}
</script>

<template>
  <section>
    <h3>Editar apunte (version {{ versionBase }})</h3>
    <form @submit.prevent="guardar()">
      <div>
        <label :for="`apunte-titulo-${props.apunte.id}`">Titulo</label>
        <input :id="`apunte-titulo-${props.apunte.id}`" v-model="titulo" type="text" required />
      </div>
      <div>
        <label :for="`apunte-contenido-${props.apunte.id}`">Contenido</label>
        <textarea :id="`apunte-contenido-${props.apunte.id}`" v-model="contenido" rows="6" />
      </div>
      <button type="submit" :disabled="guardando">Guardar</button>
    </form>

    <p v-if="mensaje">{{ mensaje }}</p>
    <p v-if="error" role="alert">{{ error }}</p>

    <div v-if="conflicto" role="alert">
      <h4>Conflicto de version</h4>
      <div>
        <p>Tu version:</p>
        <pre>{{ conflicto.contenidoLocal }}</pre>
      </div>
      <div>
        <p>Version del servidor (version {{ conflicto.actual.version }}):</p>
        <pre>{{ conflicto.actual.contenido }}</pre>
      </div>
      <button type="button" :disabled="guardando" @click="conservarMia">Conservar la mia</button>
      <button type="button" :disabled="guardando" @click="usarServidor">
        Usar la del servidor
      </button>
    </div>
  </section>
</template>
