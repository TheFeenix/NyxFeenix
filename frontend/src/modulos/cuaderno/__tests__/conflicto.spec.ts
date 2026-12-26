import { describe, expect, it } from 'vitest'

import { ErrorApi } from '@/api/cliente'
import type { Apunte } from '@/api/tipos'
import {
  estadoUsarServidor,
  extraerConflictoApunte,
  payloadConservarMia,
} from '@/modulos/cuaderno/conflicto'

const apunteServidor: Apunte = {
  id: 1,
  tema: 2,
  titulo: 'Titulo servidor',
  contenido: 'Contenido servidor',
  version: 3,
  privado: false,
  creado: '2026-01-01T00:00:00Z',
  modificado: '2026-01-02T00:00:00Z',
}

describe('logica de conflicto de apuntes', () => {
  it('extrae conflicto desde ErrorApi 409', () => {
    const error = new ErrorApi('conflicto_de_version', 'Conflicto', 409, {
      codigo: 'conflicto_de_version',
      actual: apunteServidor,
    })
    const conflicto = extraerConflictoApunte(error, 'Titulo local', 'Contenido local')
    expect(conflicto).toEqual({
      tituloLocal: 'Titulo local',
      contenidoLocal: 'Contenido local',
      actual: apunteServidor,
    })
  })

  it('devuelve null para errores que no son 409', () => {
    const error = new ErrorApi('error_api', 'Error', 400, {})
    expect(extraerConflictoApunte(error, 'A', 'B')).toBeNull()
    expect(extraerConflictoApunte(new Error('red'), 'A', 'B')).toBeNull()
  })

  it('genera payload para conservar version local con version_base del servidor', () => {
    const conflicto = {
      tituloLocal: 'Mi titulo',
      contenidoLocal: 'Mi contenido',
      actual: apunteServidor,
    }
    expect(payloadConservarMia(conflicto)).toEqual({
      version_base: 3,
      titulo: 'Mi titulo',
      contenido: 'Mi contenido',
    })
  })

  it('genera estado para usar version del servidor', () => {
    const conflicto = {
      tituloLocal: 'Mi titulo',
      contenidoLocal: 'Mi contenido',
      actual: apunteServidor,
    }
    expect(estadoUsarServidor(conflicto)).toEqual({
      titulo: 'Titulo servidor',
      contenido: 'Contenido servidor',
      versionBase: 3,
    })
  })
})
