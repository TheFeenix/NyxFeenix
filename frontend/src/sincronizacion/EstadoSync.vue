<script setup lang="ts">
import { onMounted } from 'vue'

import {
  actualizarResumenSync,
  estadoSync,
  sincronizarAhora,
} from '@/sincronizacion/sincronizador'

onMounted(async () => {
  await actualizarResumenSync()
})
</script>

<template>
  <section aria-live="polite">
    <p>
      Pendientes: {{ estadoSync.pendientes }} | Total enviado: {{ estadoSync.totalEnviados }} |
      Ultimo sync: {{ estadoSync.ultimoSync ?? 'nunca' }}
    </p>
    <p v-if="estadoSync.conflictosApuntes > 0">
      Conflictos de apuntes pendientes: {{ estadoSync.conflictosApuntes }}
    </p>
    <p v-if="estadoSync.error" role="alert">{{ estadoSync.error }}</p>
    <ul v-if="estadoSync.rechazos.length > 0">
      <li v-for="rechazo in estadoSync.rechazos" :key="rechazo.id">
        Rechazado {{ rechazo.id }}: {{ rechazo.motivo }}
      </li>
    </ul>
    <button type="button" :disabled="estadoSync.sincronizando" @click="sincronizarAhora">
      {{ estadoSync.sincronizando ? 'Sincronizando...' : 'Sincronizar ahora' }}
    </button>
  </section>
</template>
