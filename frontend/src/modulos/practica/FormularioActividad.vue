<script setup lang="ts">
import { ref } from 'vue'

import { ErrorApi } from '@/api/cliente'
import type { Apunte, TipoActividad } from '@/api/tipos'
import { useActividadesStore } from '@/stores/actividades'

const props = defineProps<{
  temaId: number
  apuntes: Apunte[]
}>()

const actividadesStore = useActividadesStore()

const tipo = ref<TipoActividad>('pregunta_respuesta')
const enunciado = ref('')
const respuestaEsperada = ref('')
const criterios = ref('')
const apunteOrigen = ref<string>('')
const error = ref('')

async function crear(): Promise<void> {
  error.value = ''
  try {
    await actividadesStore.crearActividad({
      tema: props.temaId,
      tipo: tipo.value,
      enunciado: enunciado.value,
      respuesta_esperada: respuestaEsperada.value,
      criterios: criterios.value,
      apunte_origen: apunteOrigen.value ? Number(apunteOrigen.value) : null,
    })
    enunciado.value = ''
    respuestaEsperada.value = ''
    criterios.value = ''
    apunteOrigen.value = ''
  } catch (err) {
    error.value = err instanceof ErrorApi ? err.detalle : 'No se pudo crear la actividad.'
  }
}
</script>

<template>
  <form @submit.prevent="crear">
    <h3>Nueva actividad</h3>
    <div>
      <label for="actividad-tipo">Tipo</label>
      <select id="actividad-tipo" v-model="tipo">
        <option value="pregunta_respuesta">Pregunta y respuesta</option>
        <option value="completar">Completar</option>
        <option value="respuesta_libre">Respuesta libre</option>
      </select>
    </div>
    <div>
      <label for="actividad-enunciado">Enunciado</label>
      <textarea id="actividad-enunciado" v-model="enunciado" rows="2" required />
    </div>
    <div>
      <label for="actividad-respuesta">Respuesta esperada</label>
      <textarea id="actividad-respuesta" v-model="respuestaEsperada" rows="2" required />
    </div>
    <div>
      <label for="actividad-criterios">Criterios</label>
      <textarea id="actividad-criterios" v-model="criterios" rows="2" />
    </div>
    <div>
      <label for="actividad-apunte">Apunte de origen</label>
      <select id="actividad-apunte" v-model="apunteOrigen">
        <option value="">Ninguno</option>
        <option v-for="apunte in props.apuntes" :key="apunte.id" :value="String(apunte.id)">
          {{ apunte.titulo }}
        </option>
      </select>
    </div>
    <p v-if="error" role="alert">{{ error }}</p>
    <button type="submit">Crear actividad</button>
  </form>
</template>
