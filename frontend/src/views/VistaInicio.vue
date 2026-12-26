<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <main>
    <h1>Sistema de aprendizaje</h1>
    <ul>
      <li><RouterLink to="/repaso">Iniciar sesion de repaso</RouterLink></li>
      <li><RouterLink to="/temas">Temas, apuntes y actividades</RouterLink></li>
      <li><RouterLink to="/metricas">Metricas</RouterLink></li>
      <li><RouterLink to="/ajustes">Ajustes y datos</RouterLink></li>
    </ul>
  </main>
</template>
