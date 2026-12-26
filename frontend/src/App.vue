<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'

import EstadoSync from '@/sincronizacion/EstadoSync.vue'
import { useSesionStore } from '@/stores/sesion'

const sesion = useSesionStore()
</script>

<template>
  <header>
    <nav aria-label="Navegacion principal">
      <RouterLink to="/">Inicio</RouterLink>
      <RouterLink to="/temas">Temas</RouterLink>
      <RouterLink to="/repaso">Repaso</RouterLink>
      <RouterLink to="/metricas">Metricas</RouterLink>
      <RouterLink to="/ajustes">Ajustes</RouterLink>
    </nav>
    <EstadoSync v-if="sesion.autenticado" />
  </header>

  <RouterView />
</template>

<style scoped>
nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-bottom: 0.75rem;
}
</style>
