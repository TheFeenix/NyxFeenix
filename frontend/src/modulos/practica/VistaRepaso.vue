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
const totalInicial = ref(0)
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
const progresoPorcentaje = computed(() => {
  if (totalInicial.value === 0) {
    return 0
  }
  const completadas = Math.max(0, totalInicial.value - cola.value.length)
  return Math.round((completadas / totalInicial.value) * 100)
})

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
    const ordenados = ordenarColaSesion(items, new Date())
    cola.value = ordenados
    totalInicial.value = ordenados.length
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
  <main class="page-shell page-shell-narrow">
    <div class="page-header">
      <div>
        <h1 class="page-title">Sesion de repaso</h1>
        <p v-if="actual !== null" class="page-subtitle">
          Pendientes en esta sesion: {{ cola.length }}
        </p>
      </div>
      <span v-if="actual !== null" class="badge badge-primary">
        {{ progresoPorcentaje }}%
      </span>
    </div>

    <div v-if="actual !== null" class="progress-track" style="margin-bottom: 1.25rem">
      <div class="progress-fill" :style="{ width: `${progresoPorcentaje}%` }" />
    </div>

    <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
    <div v-else-if="cargando" class="card empty-state">Cargando cola local...</div>

    <section v-else-if="actual === null && resultados.length === 0" class="card stack">
      <h2 class="section-title" style="margin: 0">No hay actividades en cola</h2>
      <p class="muted">
        Pulsa Sincronizar en la barra superior para descargar tus actividades vencidas y nuevas.
      </p>
      <div class="row">
        <button type="button" class="btn btn-primary" @click="sincronizarAhora">
          Sincronizar ahora
        </button>
      </div>
    </section>

    <section v-else-if="actual === null" class="card stack">
      <h2 class="section-title" style="margin: 0">Sesion completada</h2>
      <div class="grid-4">
        <div class="kpi-card">
          <div class="kpi-label">Respondidas</div>
          <div class="kpi-value">{{ resumen.respondidas }}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Otra vez</div>
          <div class="kpi-value">{{ resumen.otraVez }}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Dificil / Bien</div>
          <div class="kpi-value">{{ resumen.dificil + resumen.bien }}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Facil</div>
          <div class="kpi-value">{{ resumen.facil }}</div>
        </div>
      </div>
    </section>

    <article v-else class="card stack">
      <div class="row-between">
        <span class="badge badge-primary">{{ actual.actividad.tipo }}</span>
        <span v-if="actual.nueva" class="badge badge-ok">Nueva</span>
      </div>

      <h2 class="flashcard-question">{{ actual.actividad.enunciado }}</h2>

      <div class="field">
        <label for="repaso-confianza">Confianza previa (1 a 5, opcional)</label>
        <select id="repaso-confianza" v-model="confianzaPrevia" class="select">
          <option :value="null">Sin indicar</option>
          <option :value="1">1 - Muy inseguro</option>
          <option :value="2">2 - Dudoso</option>
          <option :value="3">3 - Moderado</option>
          <option :value="4">4 - Seguro</option>
          <option :value="5">5 - Muy seguro</option>
        </select>
      </div>

      <div class="field">
        <label for="repaso-respuesta">Tu respuesta</label>
        <textarea
          id="repaso-respuesta"
          v-model="respuesta"
          class="textarea"
          rows="4"
          :disabled="mostrandoRespuesta"
        />
      </div>

      <div class="checkbox-row">
        <input
          id="repaso-mental"
          v-model="respondioMentalmente"
          type="checkbox"
          :disabled="mostrandoRespuesta"
        />
        <label for="repaso-mental">Lo respondi mentalmente</label>
      </div>

      <div v-if="!mostrandoRespuesta" class="row">
        <button
          type="button"
          class="btn btn-primary btn-full"
          :disabled="!puedeMostrarRespuesta"
          @click="mostrarRespuesta"
        >
          Mostrar respuesta
        </button>
      </div>

      <div v-else class="stack">
        <div class="answer-box">
          <p class="answer-label">Respuesta esperada</p>
          <p class="answer-text">{{ actual.actividad.respuesta_esperada }}</p>
          <p v-if="actual.actividad.criterios" class="muted" style="margin-top: 0.5rem">
            Criterios: {{ actual.actividad.criterios }}
          </p>
        </div>

        <div class="stack-sm">
          <p class="muted">Califica tu recuerdo:</p>
          <div class="grid-4">
            <button type="button" class="btn-rate btn-rate-again" @click="elegirOtraVez">
              <span class="kbd">1</span>
              <span>Otra vez</span>
            </button>
            <button type="button" class="btn-rate btn-rate-hard" @click="calificar(2)">
              <span class="kbd">2</span>
              <span>Dificil</span>
            </button>
            <button type="button" class="btn-rate btn-rate-good" @click="calificar(3)">
              <span class="kbd">3</span>
              <span>Bien</span>
            </button>
            <button type="button" class="btn-rate btn-rate-easy" @click="calificar(4)">
              <span class="kbd">4</span>
              <span>Facil</span>
            </button>
          </div>
        </div>

        <div v-if="esperandoTipoError" class="diff-box stack-sm">
          <div class="field">
            <label for="repaso-tipo-error">Tipo de error (opcional)</label>
            <select id="repaso-tipo-error" v-model="tipoError" class="select">
              <option :value="null">Sin especificar</option>
              <option value="conceptual">Conceptual</option>
              <option value="procedimental">Procedimental</option>
              <option value="descuido">Descuido</option>
            </select>
          </div>
          <div class="row">
            <button type="button" class="btn btn-danger btn-sm" @click="calificar(1)">
              Confirmar Otra vez
            </button>
          </div>
        </div>
      </div>
    </article>
  </main>
</template>
