import { createRouter, createWebHistory } from 'vue-router'

import { evaluarGuardia } from '@/router/guardia'
import { useSesionStore } from '@/stores/sesion'
import VistaInicio from '@/views/VistaInicio.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/modulos/ajustes/VistaLogin.vue'),
    },
    {
      path: '/',
      name: 'inicio',
      component: VistaInicio,
    },
    {
      path: '/temas',
      name: 'temas',
      component: () => import('@/modulos/cuaderno/VistaTemas.vue'),
    },
    {
      path: '/temas/:id',
      name: 'tema',
      component: () => import('@/modulos/cuaderno/VistaTema.vue'),
    },
    {
      path: '/repaso',
      name: 'repaso',
      component: () => import('@/modulos/practica/VistaRepaso.vue'),
    },
    {
      path: '/metricas',
      name: 'metricas',
      component: () => import('@/modulos/metricas/VistaMetricas.vue'),
    },
    {
      path: '/ajustes',
      name: 'ajustes',
      component: () => import('@/modulos/ajustes/VistaAjustes.vue'),
    },
  ],
})

router.beforeEach(async (to) => evaluarGuardia(to.path, useSesionStore()))

export default router
