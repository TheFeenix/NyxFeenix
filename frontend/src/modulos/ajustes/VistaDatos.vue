<script setup lang="ts">
import { ref } from 'vue'

import { ErrorApi, solicitar } from '@/api/cliente'
import { limpiarTodoLocal } from '@/local/operaciones'
import { actualizarResumenSync } from '@/sincronizacion/sincronizador'

const confirmacion = ref('')
const mensaje = ref('')
const error = ref('')
const procesando = ref(false)

async function exportarDatos(): Promise<void> {
  mensaje.value = ''
  error.value = ''
  procesando.value = true
  try {
    const datos = await solicitar<unknown>('/api/cuenta/exportar/')
    const blob = new Blob([JSON.stringify(datos, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const enlace = document.createElement('a')
    enlace.href = url
    enlace.download = 'datos-aprendizaje.json'
    document.body.appendChild(enlace)
    enlace.click()
    enlace.remove()
    URL.revokeObjectURL(url)
    mensaje.value = 'Exportacion descargada.'
  } catch (err) {
    error.value = err instanceof ErrorApi ? err.detalle : 'No se pudieron exportar los datos.'
  } finally {
    procesando.value = false
  }
}

async function borrarDatos(): Promise<void> {
  mensaje.value = ''
  error.value = ''
  if (confirmacion.value !== 'BORRAR TODO') {
    error.value = 'Escribe exactamente BORRAR TODO para confirmar.'
    return
  }
  procesando.value = true
  try {
    await solicitar('/api/cuenta/borrar-datos/', {
      method: 'POST',
      body: JSON.stringify({ confirmacion: confirmacion.value }),
    })
    await limpiarTodoLocal()
    await actualizarResumenSync()
    confirmacion.value = ''
    mensaje.value = 'Todos los datos del servidor y del dispositivo fueron borrados.'
  } catch (err) {
    error.value = err instanceof ErrorApi ? err.detalle : 'No se pudieron borrar los datos.'
  } finally {
    procesando.value = false
  }
}
</script>

<template>
  <div class="stack">
    <section class="card stack">
      <div>
        <h2 class="section-title" style="margin: 0">Exportar datos</h2>
        <p class="muted">
          Descarga una copia completa en JSON de tus temas, apuntes, actividades, intentos y
          estados de repaso.
        </p>
      </div>
      <div class="row">
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="procesando"
          @click="exportarDatos"
        >
          Exportar datos en JSON
        </button>
      </div>
    </section>

    <section class="card card-danger stack">
      <div>
        <h2 class="section-title" style="margin: 0; color: var(--peligro-texto-suave)">
          Zona de peligro
        </h2>
        <p class="muted">
          Elimina de forma irreversible todos tus datos del servidor y de este dispositivo. Tu
          cuenta permanecera activa.
        </p>
      </div>

      <form class="stack" @submit.prevent="borrarDatos">
        <div class="field">
          <label for="confirmar-borrado">
            Para confirmar, escribe <strong>BORRAR TODO</strong>
          </label>
          <input
            id="confirmar-borrado"
            v-model="confirmacion"
            class="input"
            type="text"
            autocomplete="off"
          />
        </div>
        <div class="row">
          <button type="submit" class="btn btn-danger" :disabled="procesando">
            Borrar todos los datos
          </button>
        </div>
      </form>
    </section>

    <p v-if="mensaje" class="alert alert-ok" role="status">{{ mensaje }}</p>
    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
  </div>
</template>
