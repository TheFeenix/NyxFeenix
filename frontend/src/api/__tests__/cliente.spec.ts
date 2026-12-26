import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ErrorApi, registrarManejador403, solicitar } from '@/api/cliente'

describe('cliente HTTP', () => {
  beforeEach(() => {
    document.cookie = 'csrftoken=token-prueba; path=/'
    registrarManejador403(null)
  })

  afterEach(() => {
    vi.restoreAllMocks()
    registrarManejador403(null)
  })

  it('no agrega X-CSRFToken en GET, HEAD ni OPTIONS', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(
      async () =>
        new Response(JSON.stringify({ ok: true }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
    )

    for (const method of ['GET', 'HEAD', 'OPTIONS']) {
      await solicitar('/api/sesion/', { method })
      const llamada = fetchMock.mock.calls.at(-1)
      const opciones = llamada?.[1] as RequestInit
      const headers = new Headers(opciones.headers)
      expect(headers.has('X-CSRFToken')).toBe(false)
      expect(opciones.credentials).toBe('same-origin')
    }
  })

  it('agrega X-CSRFToken en metodos de escritura', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockImplementation(
      async () =>
        new Response(JSON.stringify({ ok: true }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
    )

    for (const method of ['POST', 'PUT', 'PATCH', 'DELETE']) {
      await solicitar('/api/temas/', { method, body: JSON.stringify({ nombre: 'A' }) })
      const llamada = fetchMock.mock.calls.at(-1)
      const opciones = llamada?.[1] as RequestInit
      const headers = new Headers(opciones.headers)
      expect(headers.get('X-CSRFToken')).toBe('token-prueba')
      expect(opciones.credentials).toBe('same-origin')
    }
  })

  it('convierte errores a ErrorApi y conserva el cuerpo en 409', async () => {
    const cuerpo409 = {
      codigo: 'conflicto_de_version',
      detalle: 'Version desactualizada',
      actual: { id: 1, version: 2, contenido: 'servidor' },
    }
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify(cuerpo409), {
        status: 409,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    await expect(solicitar('/api/apuntes/1/', { method: 'PATCH' })).rejects.toMatchObject({
      name: 'ErrorApi',
      codigo: 'conflicto_de_version',
      detalle: 'Version desactualizada',
      estado: 409,
      cuerpo: cuerpo409,
    })
  })

  it('invoca el manejador de 403 y lanza ErrorApi', async () => {
    const manejar403 = vi.fn<() => void>()
    registrarManejador403(manejar403)
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: 'Forbidden' }), {
        status: 403,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    let capturado: unknown = null
    try {
      await solicitar('/api/temas/')
    } catch (error) {
      capturado = error
    }

    expect(manejar403).toHaveBeenCalledTimes(1)
    expect(capturado).toBeInstanceOf(ErrorApi)
    expect((capturado as ErrorApi).estado).toBe(403)
  })

  it('devuelve undefined en respuesta 204', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(null, { status: 204 }))
    const resultado = await solicitar('/api/temas/1/', { method: 'DELETE' })
    expect(resultado).toBeUndefined()
  })
})
