<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import { ErrorApi } from '@/api/cliente'
import { useSesionStore } from '@/stores/sesion'

const router = useRouter()
const sesion = useSesionStore()

const usuario = ref('')
const clave = ref('')
const error = ref('')
const enviando = ref(false)

async function enviar(): Promise<void> {
  error.value = ''
  enviando.value = true
  try {
    await sesion.iniciarSesion(usuario.value, clave.value)
    await router.push('/')
  } catch (err) {
    if (err instanceof ErrorApi) {
      error.value = err.detalle
    } else {
      error.value = 'No se pudo iniciar sesion.'
    }
  } finally {
    enviando.value = false
  }
}
</script>

<template>
  <main>
    <h1>Iniciar sesion</h1>
    <form @submit.prevent="enviar">
      <div>
        <label for="login-usuario">Usuario</label>
        <input id="login-usuario" v-model="usuario" type="text" required autocomplete="username" />
      </div>
      <div>
        <label for="login-clave">Clave</label>
        <input
          id="login-clave"
          v-model="clave"
          type="password"
          required
          autocomplete="current-password"
        />
      </div>
      <p v-if="error" role="alert">{{ error }}</p>
      <button type="submit" :disabled="enviando">Entrar</button>
    </form>
  </main>
</template>
