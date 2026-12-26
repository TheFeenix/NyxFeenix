import 'fake-indexeddb/auto'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { registrarManejador403 } from '@/api/cliente'
import type { Actividad, IntentoEntrada } from '@/api/tipos'
import {
  contarPendientes,
  guardarIntentoLocal,
  limpiarTodoLocal,
  listarColaLocal,
  listarIntentosRechazados,
  obtenerMetaSync,
} from '@/local/operaciones'
import { cancelarReintento, enviarPendientes, sincronizarAhora } from '@/sincronizacion/sincronizador'

function actividad(id: number): Actividad {
  return {
    id,
    tema: 1,
    tipo: 'pregunta_respuesta',
    enunciado: `Q${id}`,
    respuesta_esperada: `A${id}`,
    criterios: '',
    estado: 'aprobada',
    apunte_origen: null,
    creado: '2026-01-01T00:00:00Z',
  }
}

function intento(id: string, actividadId: number): IntentoEntrada {
  return {
    id,
    actividad: actividadId,
    momento: '2026-01-01T12:00:00Z',
    respuesta: 'r',
    resultado: 3,
    confianza_previa: 3,
    tiempo_ms: 1000,
    nivel_ayuda: 0,
    tipo_error: null,
    sesion: '00000000-0000-0000-0000-000000000001',
  }
}

describe('sincronizador', () => {
  beforeEach(async () => {
    cancelarReintento()
    registrarManejador403(null)
    await limpiarTodoLocal()
  })

  afterEach(() => {
    cancelarReintento()
    registrarManejador403(null)
    vi.restoreAllMocks()
  })

  it('maneja lote parcialmente aceptado y conserva rechazados con su motivo', async () => {
    await guardarIntentoLocal(intento('a1', 1))
    await guardarIntentoLocal(intento('d1', 2))
    await guardarIntentoLocal(intento('r1', 3))

    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          aceptados: ['a1'],
          duplicados: ['d1'],
          rechazados: [{ id: 'r1', motivo: 'dato invalido' }],
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } },
      ),
    )

    await sincronizarAhora()
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(await contarPendientes()).toBe(1)
    expect((await obtenerMetaSync()).total_enviados).toBe(2)
    const rechazados = await listarIntentosRechazados()
    expect(rechazados.map((item) => [item.id, item.motivo_rechazo])).toEqual([
      ['r1', 'dato invalido'],
    ])
  })

  it('es idempotente y actualiza cola solo tras enviar sin pendientes', async () => {
    await guardarIntentoLocal(intento('u1', 1))

    const fetchMock = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ aceptados: ['u1'], duplicados: [], rechazados: [] }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            generada_en: '2026-01-02T00:00:00Z',
            items: [{ actividad: actividad(2), proximo_repaso: null, nueva: true }],
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } },
        ),
      )

    await sincronizarAhora()
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(await contarPendientes()).toBe(0)
    expect((await listarColaLocal()).map((item) => item.actividad_id)).toEqual([2])
    expect((await obtenerMetaSync()).total_enviados).toBe(1)
  })

  it('ante error de red deja todo pendiente y no pide la cola', async () => {
    await guardarIntentoLocal(intento('u1', 1))
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(new TypeError('offline'))

    const resultado = await enviarPendientes()
    expect(resultado).toEqual({ ok: false, detenido403: false, errorRed: true })
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(await contarPendientes()).toBe(1)
  })

  it('ante 403 detiene la sincronizacion, avisa y conserva pendientes', async () => {
    await guardarIntentoLocal(intento('u1', 1))
    const manejar403 = vi.fn<() => void>()
    registrarManejador403(manejar403)

    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: 'No autenticado' }), {
        status: 403,
        headers: { 'Content-Type': 'application/json' },
      }),
    )

    await sincronizarAhora()
    expect(fetchMock).toHaveBeenCalledTimes(1)
    expect(manejar403).toHaveBeenCalledTimes(1)
    expect(await contarPendientes()).toBe(1)
  })
})
