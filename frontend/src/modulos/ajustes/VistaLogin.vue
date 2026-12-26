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
  <main class="auth-wrap">
    <div class="card auth-card stack">
      <div class="row">
        <span class="brand-mark" aria-hidden="true">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
            <path d="M4 19L12 5L20 19H15.5L12 12.5L8.5 19H4Z" fill="currentColor" />
          </svg>
        </span>
        <div>
          <h1 class="section-title" style="margin: 0">NyxFeenix</h1>
          <p class="muted">Inicia sesion para continuar</p>
        </div>
      </div>

      <form class="stack" @submit.prevent="enviar">
        <div class="field">
          <label for="login-usuario">Usuario</label>
          <input
            id="login-usuario"
            v-model="usuario"
            class="input"
            type="text"
            required
            autocomplete="username"
          />
        </div>
        <div class="field">
          <label for="login-clave">Clave</label>
          <input
            id="login-clave"
            v-model="clave"
            class="input"
            type="password"
            required
            autocomplete="current-password"
          />
        </div>
        <p v-if="error" class="alert alert-error" role="alert">{{ error }}</p>
        <button type="submit" class="btn btn-primary btn-full" :disabled="enviando">
          {{ enviando ? 'Entrando...' : 'Entrar' }}
        </button>
      </form>
    </div>
  </main>
</template>
