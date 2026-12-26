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
  <form class="stack" @submit.prevent="crear">
    <h3 style="margin: 0; font-size: 1rem">Nueva actividad</h3>
    <div class="grid-2">
      <div class="field">
        <label for="actividad-tipo">Tipo</label>
        <select id="actividad-tipo" v-model="tipo" class="select">
          <option value="pregunta_respuesta">Pregunta y respuesta</option>
          <option value="completar">Completar</option>
          <option value="respuesta_libre">Respuesta libre</option>
        </select>
      </div>
      <div class="field">
        <label for="actividad-apunte">Apunte de origen</label>
        <select id="actividad-apunte" v-model="apunteOrigen" class="select">
          <option value="">Ninguno</option>
          <option v-for="apunte in props.apuntes" :key="apunte.id" :value="String(apunte.id)">
            {{ apunte.titulo }}
          </option>
        </select>
      </div>
    </div>
    <div class="grid-2">
      <div class="field">
        <label for="actividad-enunciado">Enunciado</label>
        <textarea id="actividad-enunciado" v-model="enunciado" class="textarea" rows="3" required />
      </div>
      <div class="field">
        <label for="actividad-respuesta">Respuesta esperada</label>
        <textarea
          id="actividad-respuesta"
          v-model="respuestaEsperada"
          class="textarea"
          rows="3"
          required
        />
      </div>
    </div>
    <div class="field">
      <label for="actividad-criterios">Criterios (opcional)</label>
      <textarea id="actividad-criterios" v-model="criterios" class="textarea" rows="2" />
    </div>
    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <div class="row">
      <button type="submit" class="btn btn-primary">Crear actividad</button>
    </div>
  </form>
</template>
