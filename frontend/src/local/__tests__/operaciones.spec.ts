import 'fake-indexeddb/auto'
import { beforeEach, describe, expect, it } from 'vitest'

import type { Actividad, IntentoEntrada, ItemCola } from '@/api/tipos'
import {
  contarPendientes,
  guardarIntentoLocal,
  limpiarTodoLocal,
  listarColaLocal,
  listarPendientes,
  marcarEnviados,
  obtenerMetaSync,
  reemplazarCola,
  siguienteDeCola,
} from '@/local/operaciones'

function crearActividad(id: number, enunciado = `Pregunta ${id}`): Actividad {
  return {
    id,
    tema: 1,
    tipo: 'pregunta_respuesta',
    enunciado,
    respuesta_esperada: 'Respuesta',
    criterios: '',
    estado: 'aprobada',
    apunte_origen: null,
    creado: '2026-01-01T00:00:00Z',
  }
}

function crearIntento(id: string, actividad: number, resultado: 1 | 2 | 3 | 4): IntentoEntrada {
  return {
    id,
    actividad,
    momento: '2026-01-01T12:00:00Z',
    respuesta: 'r',
    resultado,
    confianza_previa: 3,
    tiempo_ms: 1000,
    nivel_ayuda: 0,
    tipo_error: null,
    sesion: '00000000-0000-0000-0000-000000000099',
  }
}

describe('almacenamiento local Dexie', () => {
  beforeEach(async () => {
    await limpiarTodoLocal()
  })

  it('guarda intentos y retira de la cola cuando resultado >= 2', async () => {
    const items: ItemCola[] = [
      { actividad: crearActividad(1), proximo_repaso: '2026-01-01T10:00:00Z', nueva: false },
      { actividad: crearActividad(2), proximo_repaso: '2026-01-01T11:00:00Z', nueva: false },
    ]
    await reemplazarCola(items)

    await guardarIntentoLocal(crearIntento('u1', 1, 1))
    expect((await listarColaLocal()).map((c) => c.actividad_id)).toEqual([1, 2])

    await guardarIntentoLocal(crearIntento('u2', 2, 3))
    expect((await listarColaLocal()).map((c) => c.actividad_id)).toEqual([1])
    expect(await contarPendientes()).toBe(2)
  })

  it('reemplazarCola excluye actividades con intentos pendientes', async () => {
    await guardarIntentoLocal(crearIntento('u1', 1, 3))
    const items: ItemCola[] = [
      { actividad: crearActividad(1), proximo_repaso: '2026-01-01T10:00:00Z', nueva: false },
      { actividad: crearActividad(2), proximo_repaso: null, nueva: true },
    ]
    await reemplazarCola(items)
    expect((await listarColaLocal()).map((c) => c.actividad_id)).toEqual([2])
  })

  it('marcarEnviados actualiza estado e incrementa total_enviados sin duplicar', async () => {
    await guardarIntentoLocal(crearIntento('u1', 1, 3))
    await guardarIntentoLocal(crearIntento('u2', 2, 4))

    await marcarEnviados(['u1'])
    await marcarEnviados(['u1', 'u2'])

    const pendientes = await listarPendientes()
    expect(pendientes).toEqual([])
    const meta = await obtenerMetaSync()
    expect(meta.total_enviados).toBe(2)
  })

  it('siguienteDeCola prioriza vencidas y luego nuevas', async () => {
    const items: ItemCola[] = [
      { actividad: crearActividad(1), proximo_repaso: null, nueva: true },
      { actividad: crearActividad(2), proximo_repaso: '2026-01-05T10:00:00Z', nueva: false },
      { actividad: crearActividad(3), proximo_repaso: '2026-01-01T10:00:00Z', nueva: false },
    ]
    await reemplazarCola(items)

    const primera = await siguienteDeCola(new Date('2026-01-02T00:00:00Z'))
    expect(primera?.actividad_id).toBe(3)

    await guardarIntentoLocal(crearIntento('u3', 3, 3))
    const segunda = await siguienteDeCola(new Date('2026-01-02T00:00:00Z'))
    expect(segunda?.actividad_id).toBe(1)
  })

  it('limpiarTodoLocal vacia todas las tablas', async () => {
    await guardarIntentoLocal(crearIntento('u1', 1, 3))
    await marcarEnviados(['u1'])
    await reemplazarCola([{ actividad: crearActividad(2), proximo_repaso: null, nueva: true }])

    await limpiarTodoLocal()
    expect(await listarColaLocal()).toEqual([])
    expect(await contarPendientes()).toBe(0)
    expect((await obtenerMetaSync()).total_enviados).toBe(0)
  })
})
