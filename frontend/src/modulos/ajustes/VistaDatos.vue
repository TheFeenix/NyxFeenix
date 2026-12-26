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
  <section>
    <h2>Exportar y borrar datos</h2>
    <p>
      <button type="button" :disabled="procesando" @click="exportarDatos">
        Exportar datos en JSON
      </button>
    </p>

    <form @submit.prevent="borrarDatos">
      <div>
        <label for="confirmar-borrado">
          Para borrar todos tus datos, escribe <strong>BORRAR TODO</strong>
        </label>
        <input id="confirmar-borrado" v-model="confirmacion" type="text" autocomplete="off" />
      </div>
      <button type="submit" :disabled="procesando">Borrar todos los datos</button>
    </form>

    <p v-if="mensaje" role="status">{{ mensaje }}</p>
    <p v-if="error" role="alert">{{ error }}</p>
  </section>
</template>
