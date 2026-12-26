<script setup lang="ts">
import { computed, onMounted } from 'vue'

import {
  actualizarResumenSync,
  estadoSync,
  sincronizarAhora,
} from '@/sincronizacion/sincronizador'

onMounted(async () => {
  await actualizarResumenSync()
})

const textoEstado = computed(() => {
  if (estadoSync.value.sincronizando) {
    return 'Sincronizando...'
  }
  if (estadoSync.value.pendientes > 0) {
    return `${estadoSync.value.pendientes} pendientes`
  }
  return `Al dia · ${estadoSync.value.totalEnviados} enviados`
})

const clasePunto = computed(() => {
  if (estadoSync.value.error) {
    return 'sync-dot sync-dot-error'
  }
  if (estadoSync.value.pendientes > 0) {
    return 'sync-dot sync-dot-pending'
  }
  return 'sync-dot'
})

const detalleTooltip = computed(
  () =>
    `Pendientes: ${estadoSync.value.pendientes} | Total enviado: ${estadoSync.value.totalEnviados} | Ultimo sync: ${estadoSync.value.ultimoSync ?? 'nunca'}`,
)
</script>

<template>
  <div aria-live="polite">
    <div class="sync-bar" :title="detalleTooltip">
      <span :class="clasePunto" aria-hidden="true" />
      <span>{{ textoEstado }}</span>
      <button
        type="button"
        class="btn btn-secondary btn-sm"
        :disabled="estadoSync.sincronizando"
        @click="sincronizarAhora"
      >
        {{ estadoSync.sincronizando ? '...' : 'Sincronizar' }}
      </button>
    </div>

    <div
      v-if="
        estadoSync.error ||
        estadoSync.conflictosApuntes > 0 ||
        estadoSync.rechazos.length > 0
      "
      class="sync-alerts stack-sm"
    >
      <p v-if="estadoSync.error" class="alert alert-error" role="alert">
        {{ estadoSync.error }}
      </p>
      <p v-if="estadoSync.conflictosApuntes > 0" class="alert alert-warn">
        Conflictos de apuntes pendientes: {{ estadoSync.conflictosApuntes }}
      </p>
      <ul v-if="estadoSync.rechazos.length > 0" class="list-clean stack-sm">
        <li
          v-for="rechazo in estadoSync.rechazos"
          :key="rechazo.id"
          class="alert alert-error"
        >
          Rechazado {{ rechazo.id }}: {{ rechazo.motivo }}
        </li>
      </ul>
    </div>
  </div>
</template>
