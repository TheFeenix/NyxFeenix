<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import type { TipoErrorIntento } from '@/api/tipos'
import type { RegistroCola } from '@/local/bd'
import { guardarIntentoLocal, listarColaLocal } from '@/local/operaciones'
import {
  aplicarResultadoACola,
  calcularResumenSesion,
  ordenarColaSesion,
} from '@/modulos/practica/sesion'
import { sincronizarAhora } from '@/sincronizacion/sincronizador'

const cola = ref<RegistroCola[]>([])
const cargando = ref(true)
const sesionId = ref('')
const respuesta = ref('')
const respondioMentalmente = ref(false)
const confianzaPrevia = ref<1 | 2 | 3 | 4 | 5 | null>(null)
const tipoError = ref<TipoErrorIntento | null>(null)
const esperandoTipoError = ref(false)
const mostrandoRespuesta = ref(false)
const inicioEnunciadoMs = ref(0)
const resultados = ref<Array<1 | 2 | 3 | 4>>([])
const error = ref('')
const sincronizadoAlTerminar = ref(false)

const actual = computed<RegistroCola | null>(() => cola.value[0] ?? null)
const puedeMostrarRespuesta = computed(
  () => respuesta.value.trim().length > 0 || respondioMentalmente.value,
)
const resumen = computed(() => calcularResumenSesion(resultados.value))

function resetearTarjeta(): void {
  respuesta.value = ''
  respondioMentalmente.value = false
  confianzaPrevia.value = null
  tipoError.value = null
  esperandoTipoError.value = false
  mostrandoRespuesta.value = false
  inicioEnunciadoMs.value = Date.now()
}

function crearUuid(): string {
  if (typeof crypto === 'undefined' || typeof crypto.randomUUID !== 'function') {
    throw new Error('crypto.randomUUID no esta disponible en este navegador.')
  }
  return crypto.randomUUID()
}

function manejarTecla(evento: KeyboardEvent): void {
  const objetivo = evento.target as HTMLElement | null
  const etiqueta = objetivo?.tagName.toLowerCase()
  if (etiqueta === 'input' || etiqueta === 'textarea' || etiqueta === 'select') {
    return
  }
  if (!mostrandoRespuesta.value || actual.value === null) {
    return
  }
  if (evento.key === '1') {
    evento.preventDefault()
    esperandoTipoError.value = true
  } else if (evento.key === '2') {
    evento.preventDefault()
    void calificar(2)
  } else if (evento.key === '3') {
    evento.preventDefault()
    void calificar(3)
  } else if (evento.key === '4') {
    evento.preventDefault()
    void calificar(4)
  }
}

onMounted(async () => {
  window.addEventListener('keydown', manejarTecla)
  try {
    sesionId.value = crearUuid()
    const items = await listarColaLocal()
    cola.value = ordenarColaSesion(items, new Date())
    resetearTarjeta()
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'No se pudo cargar la cola local.'
  } finally {
    cargando.value = false
  }
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', manejarTecla)
})

function mostrarRespuesta(): void {
  if (!puedeMostrarRespuesta.value) {
    return
  }
  mostrandoRespuesta.value = true
}

function elegirOtraVez(): void {
  esperandoTipoError.value = true
}

async function calificar(resultado: 1 | 2 | 3 | 4): Promise<void> {
  if (actual.value === null) {
    return
  }
  try {
    const tiempoMs = Math.max(0, Date.now() - inicioEnunciadoMs.value)
    await guardarIntentoLocal({
      id: crearUuid(),
      actividad: actual.value.actividad.id,
      momento: new Date().toISOString(),
      respuesta: respondioMentalmente.value && !respuesta.value.trim() ? '' : respuesta.value,
      resultado,
      confianza_previa: confianzaPrevia.value,
      tiempo_ms: tiempoMs,
      nivel_ayuda: 0,
      tipo_error: resultado === 1 ? tipoError.value : null,
      sesion: sesionId.value,
    })
    resultados.value.push(resultado)
    cola.value = aplicarResultadoACola(cola.value, resultado)
    resetearTarjeta()
    if (cola.value.length === 0 && !sincronizadoAlTerminar.value) {
      sincronizadoAlTerminar.value = true
      await sincronizarAhora()
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : 'No se pudo guardar el intento local.'
  }
}
</script>

<template>
  <main>
    <h1>Sesion de repaso</h1>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="cargando">Cargando cola local...</p>

    <section v-else-if="actual === null && resultados.length === 0">
      <p>La cola local esta vacia. Sincroniza para descargar tus actividades.</p>
    </section>

    <section v-else-if="actual === null">
      <h2>Sesion completada</h2>
      <p>Respondidas: {{ resumen.respondidas }}</p>
      <p>Otra vez: {{ resumen.otraVez }}</p>
      <p>Dificil: {{ resumen.dificil }}</p>
      <p>Bien: {{ resumen.bien }}</p>
      <p>Facil: {{ resumen.facil }}</p>
    </section>

    <section v-else>
      <p>Pendientes en esta sesion: {{ cola.length }}</p>
      <article>
        <h2>{{ actual.actividad.enunciado }}</h2>

        <div>
          <label for="repaso-confianza">Confianza previa (1 a 5, opcional)</label>
          <select id="repaso-confianza" v-model="confianzaPrevia">
            <option :value="null">Sin indicar</option>
            <option :value="1">1</option>
            <option :value="2">2</option>
            <option :value="3">3</option>
            <option :value="4">4</option>
            <option :value="5">5</option>
          </select>
        </div>

        <div>
          <label for="repaso-respuesta">Tu respuesta</label>
          <textarea
            id="repaso-respuesta"
            v-model="respuesta"
            rows="4"
            :disabled="mostrandoRespuesta"
          />
        </div>

        <div>
          <input
            id="repaso-mental"
            v-model="respondioMentalmente"
            type="checkbox"
            :disabled="mostrandoRespuesta"
          />
          <label for="repaso-mental">Lo respondi mentalmente</label>
        </div>

        <button
          v-if="!mostrandoRespuesta"
          type="button"
          :disabled="!puedeMostrarRespuesta"
          @click="mostrarRespuesta"
        >
          Mostrar respuesta
        </button>

        <div v-else>
          <h3>Respuesta esperada</h3>
          <p>{{ actual.actividad.respuesta_esperada }}</p>
          <p v-if="actual.actividad.criterios">Criterios: {{ actual.actividad.criterios }}</p>

          <p>Califica tu recuerdo (teclas 1 a 4):</p>
          <div class="acciones-calificacion">
            <button type="button" @click="elegirOtraVez">1. Otra vez</button>
            <button type="button" @click="calificar(2)">2. Dificil</button>
            <button type="button" @click="calificar(3)">3. Bien</button>
            <button type="button" @click="calificar(4)">4. Facil</button>
          </div>

          <div v-if="esperandoTipoError">
            <label for="repaso-tipo-error">Tipo de error (opcional)</label>
            <select id="repaso-tipo-error" v-model="tipoError">
              <option :value="null">Sin especificar</option>
              <option value="conceptual">Conceptual</option>
              <option value="procedimental">Procedimental</option>
              <option value="descuido">Descuido</option>
            </select>
            <button type="button" @click="calificar(1)">Confirmar Otra vez</button>
          </div>
        </div>
      </article>
    </section>
  </main>
</template>
