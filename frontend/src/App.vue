<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'

import EstadoSync from '@/sincronizacion/EstadoSync.vue'
import { useSesionStore } from '@/stores/sesion'

const sesion = useSesionStore()
</script>

<template>
  <header v-if="sesion.autenticado" class="topbar">
    <div class="topbar-inner">
      <div class="row">
        <RouterLink to="/" class="brand">
          <span class="brand-mark" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
              <path
                d="M4 19L12 5L20 19H15.5L12 12.5L8.5 19H4Z"
                fill="currentColor"
              />
            </svg>
          </span>
          <span>NyxFeenix</span>
        </RouterLink>

        <nav class="nav-links" aria-label="Navegacion principal">
          <RouterLink to="/" class="nav-link" exact-active-class="nav-link-active">
            Inicio
          </RouterLink>
          <RouterLink to="/temas" class="nav-link" active-class="nav-link-active">
            Temas
          </RouterLink>
          <RouterLink to="/repaso" class="nav-link" active-class="nav-link-active">
            Repaso
          </RouterLink>
          <RouterLink to="/metricas" class="nav-link" active-class="nav-link-active">
            Metricas
          </RouterLink>
          <RouterLink to="/ajustes" class="nav-link" active-class="nav-link-active">
            Ajustes
          </RouterLink>
        </nav>
      </div>

      <EstadoSync />
    </div>
  </header>

  <RouterView />
</template>
