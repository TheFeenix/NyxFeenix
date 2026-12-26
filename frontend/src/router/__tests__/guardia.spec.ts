import { describe, expect, it, vi } from 'vitest'

import { evaluarGuardia } from '@/router/guardia'

describe('guardia de rutas', () => {
  it('redirige a /login cuando no hay sesion', async () => {
    const cargarSesion = vi.fn<() => Promise<void>>(async () => undefined)
    const sesion = { autenticado: false, inicializado: false, cargarSesion }

    const resultado = await evaluarGuardia('/temas', sesion)
    expect(cargarSesion).toHaveBeenCalledTimes(1)
    expect(resultado).toBe('/login')
  })

  it('permite permanecer en /login sin sesion', async () => {
    const sesion = {
      autenticado: false,
      inicializado: true,
      cargarSesion: vi.fn<() => Promise<void>>(async () => undefined),
    }

    const resultado = await evaluarGuardia('/login', sesion)
    expect(resultado).toBe(true)
  })

  it('redirige de /login a / cuando hay sesion', async () => {
    const sesion = {
      autenticado: true,
      inicializado: true,
      cargarSesion: vi.fn<() => Promise<void>>(async () => undefined),
    }

    const resultado = await evaluarGuardia('/login', sesion)
    expect(resultado).toBe('/')
  })

  it('permite entrar a rutas protegidas cuando hay sesion', async () => {
    const cargarSesion = vi.fn<() => Promise<void>>(async () => undefined)
    const sesion = { autenticado: true, inicializado: true, cargarSesion }

    const resultado = await evaluarGuardia('/repaso', sesion)
    expect(cargarSesion).not.toHaveBeenCalled()
    expect(resultado).toBe(true)
  })

  it('si cargarSesion falla redirige a /login sin bucle', async () => {
    const sesion = {
      autenticado: false,
      inicializado: false,
      cargarSesion: vi.fn<() => Promise<void>>(async () => {
        throw new Error('sin red')
      }),
    }

    expect(await evaluarGuardia('/temas', sesion)).toBe('/login')
    expect(await evaluarGuardia('/login', sesion)).toBe(true)
  })
})
