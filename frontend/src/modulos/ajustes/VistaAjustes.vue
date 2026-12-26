<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import VistaDatos from '@/modulos/ajustes/VistaDatos.vue'
import { useSesionStore } from '@/stores/sesion'

const CLAVE_TAMANO = 'tamano_texto_px'
const router = useRouter()
const sesion = useSesionStore()
const tamanoTexto = ref(16)

function aplicarTamano(px: number): void {
  document.documentElement.style.setProperty('--tamano-texto', `${px}px`)
  localStorage.setItem(CLAVE_TAMANO, String(px))
}

onMounted(() => {
  const guardado = Number(localStorage.getItem(CLAVE_TAMANO))
  if (guardado >= 14 && guardado <= 24) {
    tamanoTexto.value = guardado
    aplicarTamano(guardado)
  }
})

function alCambiarTamano(): void {
  aplicarTamano(tamanoTexto.value)
}

async function salir(): Promise<void> {
  await sesion.cerrarSesion()
  await router.push('/login')
}
</script>

<template>
  <main>
    <h1>Ajustes</h1>

    <section>
      <h2>Accesibilidad</h2>
      <div>
        <label for="ajustes-tamano-texto">Tamano de texto ({{ tamanoTexto }}px)</label>
        <input
          id="ajustes-tamano-texto"
          v-model.number="tamanoTexto"
          type="range"
          min="14"
          max="24"
          step="1"
          @input="alCambiarTamano"
        />
      </div>
    </section>

    <VistaDatos />

    <section>
      <h2>Sesion</h2>
      <p v-if="sesion.usuario">Usuario actual: {{ sesion.usuario }}</p>
      <button type="button" @click="salir">Cerrar sesion</button>
    </section>
  </main>
</template>
