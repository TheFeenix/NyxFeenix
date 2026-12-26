import { describe, expect, it } from 'vitest'

import type { RegistroCola } from '@/local/bd'
import {
  aplicarResultadoACola,
  calcularResumenSesion,
  ordenarColaSesion,
} from '@/modulos/practica/sesion'

function item(id: number, proximoRepaso: string | null, nueva: boolean): RegistroCola {
  return {
    actividad_id: id,
    proximo_repaso: proximoRepaso,
    nueva,
    actividad: {
      id,
      tema: 1,
      tipo: 'pregunta_respuesta',
      enunciado: `Q${id}`,
      respuesta_esperada: `A${id}`,
      criterios: '',
      estado: 'aprobada',
      apunte_origen: null,
      creado: '2026-01-01T00:00:00Z',
    },
  }
}

describe('logica pura de sesion de repaso', () => {
  it('ordena vencidas por proximo_repaso y luego nuevas por id', () => {
    const items = [
      item(5, null, true),
      item(2, '2026-01-03T10:00:00Z', false),
      item(1, '2026-01-01T10:00:00Z', false),
      item(3, null, true),
      item(4, '2026-01-10T10:00:00Z', false),
    ]
    const ordenados = ordenarColaSesion(items, new Date('2026-01-05T00:00:00Z'))
    expect(ordenados.map((x) => x.actividad_id)).toEqual([1, 2, 3, 5])
  })

  it('reencola al final cuando el resultado es Otra vez (1)', () => {
    const cola = [item(1, null, true), item(2, null, true), item(3, null, true)]
    expect(aplicarResultadoACola(cola, 1).map((x) => x.actividad_id)).toEqual([2, 3, 1])
    expect(aplicarResultadoACola(cola, 3).map((x) => x.actividad_id)).toEqual([2, 3])
  })

  it('calcula el resumen final de resultados', () => {
    expect(calcularResumenSesion([1, 2, 3, 3, 4])).toEqual({
      respondidas: 5,
      otraVez: 1,
      dificil: 1,
      bien: 2,
      facil: 1,
    })
  })
})
