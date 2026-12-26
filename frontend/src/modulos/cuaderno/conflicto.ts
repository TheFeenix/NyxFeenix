import { ErrorApi } from '@/api/cliente'
import type { Apunte } from '@/api/tipos'

export interface EstadoConflictoApunte {
  tituloLocal: string
  contenidoLocal: string
  actual: Apunte
}

export function extraerConflictoApunte(
  error: unknown,
  tituloLocal: string,
  contenidoLocal: string,
): EstadoConflictoApunte | null {
  if (!(error instanceof ErrorApi) || error.estado !== 409) {
    return null
  }
  if (typeof error.cuerpo !== 'object' || error.cuerpo === null || !('actual' in error.cuerpo)) {
    return null
  }
  const actual = (error.cuerpo as { actual?: Apunte }).actual
  if (!actual || typeof actual.version !== 'number') {
    return null
  }
  return {
    tituloLocal,
    contenidoLocal,
    actual,
  }
}

export function payloadConservarMia(conflicto: EstadoConflictoApunte): {
  version_base: number
  titulo: string
  contenido: string
} {
  return {
    version_base: conflicto.actual.version,
    titulo: conflicto.tituloLocal,
    contenido: conflicto.contenidoLocal,
  }
}

export function estadoUsarServidor(conflicto: EstadoConflictoApunte): {
  titulo: string
  contenido: string
  versionBase: number
} {
  return {
    titulo: conflicto.actual.titulo,
    contenido: conflicto.actual.contenido,
    versionBase: conflicto.actual.version,
  }
}
