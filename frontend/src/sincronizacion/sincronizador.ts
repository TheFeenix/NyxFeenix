import { ref } from 'vue'

import { ErrorApi, solicitar } from '@/api/cliente'
import type { Apunte, IntentoEntrada, RespuestaCola, RespuestaLote } from '@/api/tipos'
import {
  contarPendientes,
  eliminarApuntePendiente,
  listarApuntesPendientes,
  listarIntentosRechazados,
  listarPendientes,
  marcarConflictoApunte,
  marcarEnviados,
  marcarRechazoIntento,
  obtenerMetaSync,
  reemplazarCola,
  registrarUltimoSync,
} from '@/local/operaciones'
import { extraerConflictoApunte } from '@/modulos/cuaderno/conflicto'

export interface RechazoVisible {
  id: string
  motivo: string
}

export const estadoSync = ref({
  sincronizando: false,
  pendientes: 0,
  ultimoSync: null as string | null,
  totalEnviados: 0,
  rechazos: [] as RechazoVisible[],
  conflictosApuntes: 0,
  error: '',
})

const TAMANO_LOTE = 100
let temporizadorReintento: ReturnType<typeof setTimeout> | null = null
let esperaActualMs = 2000
let enCurso = false

function aPayloadIntento(registro: IntentoEntrada): IntentoEntrada {
  return {
    id: registro.id,
    actividad: registro.actividad,
    momento: registro.momento,
    respuesta: registro.respuesta,
    resultado: registro.resultado,
    confianza_previa: registro.confianza_previa,
    tiempo_ms: registro.tiempo_ms,
    nivel_ayuda: registro.nivel_ayuda,
    tipo_error: registro.tipo_error,
    sesion: registro.sesion,
  }
}

export async function actualizarResumenSync(): Promise<void> {
  const [pendientes, meta, rechazados, apuntesPendientes] = await Promise.all([
    contarPendientes(),
    obtenerMetaSync(),
    listarIntentosRechazados(),
    listarApuntesPendientes(),
  ])
  estadoSync.value.pendientes = pendientes
  estadoSync.value.ultimoSync = meta.ultimo_sync
  estadoSync.value.totalEnviados = meta.total_enviados
  estadoSync.value.rechazos = rechazados.map((item) => ({
    id: item.id,
    motivo: item.motivo_rechazo ?? 'rechazado',
  }))
  estadoSync.value.conflictosApuntes = apuntesPendientes.filter(
    (item) => item.conflicto !== null,
  ).length
}

function esErrorDeRed(error: unknown): boolean {
  return !(error instanceof ErrorApi)
}

function programarReintento(): void {
  if (temporizadorReintento !== null) {
    return
  }
  const demora = esperaActualMs
  esperaActualMs = Math.min(esperaActualMs * 2, 60000)
  temporizadorReintento = setTimeout(() => {
    temporizadorReintento = null
    void sincronizarAhora()
  }, demora)
}

export function cancelarReintento(): void {
  if (temporizadorReintento !== null) {
    clearTimeout(temporizadorReintento)
    temporizadorReintento = null
  }
  esperaActualMs = 2000
}

export async function enviarPendientes(): Promise<{
  ok: boolean
  detenido403: boolean
  errorRed: boolean
}> {
  const pendientes = (await listarPendientes()).filter((item) => item.motivo_rechazo === null)
  for (let i = 0; i < pendientes.length; i += TAMANO_LOTE) {
    const lote = pendientes.slice(i, i + TAMANO_LOTE).map(aPayloadIntento)
    try {
      const respuesta = await solicitar<RespuestaLote>('/api/intentos/lote/', {
        method: 'POST',
        body: JSON.stringify({ intentos: lote }),
      })
      const completados = [...respuesta.aceptados, ...respuesta.duplicados]
      await marcarEnviados(completados)
      for (const rechazo of respuesta.rechazados) {
        if (rechazo.id !== null) {
          await marcarRechazoIntento(rechazo.id, rechazo.motivo)
        }
      }
    } catch (error) {
      if (error instanceof ErrorApi && error.estado === 403) {
        return { ok: false, detenido403: true, errorRed: false }
      }
      if (esErrorDeRed(error)) {
        return { ok: false, detenido403: false, errorRed: true }
      }
      throw error
    }
  }
  const restantes = await contarPendientes()
  return { ok: restantes === 0, detenido403: false, errorRed: false }
}

export async function enviarApuntesPendientes(): Promise<{
  detenido403: boolean
  errorRed: boolean
}> {
  const pendientes = (await listarApuntesPendientes()).filter((item) => item.conflicto === null)
  for (const item of pendientes) {
    try {
      await solicitar<Apunte>(`/api/apuntes/${item.apunte_id}/`, {
        method: 'PATCH',
        body: JSON.stringify({
          version_base: item.version_base,
          titulo: item.titulo,
          contenido: item.contenido,
        }),
      })
      await eliminarApuntePendiente(item.apunte_id)
    } catch (error) {
      if (error instanceof ErrorApi && error.estado === 403) {
        return { detenido403: true, errorRed: false }
      }
      const conflicto = extraerConflictoApunte(error, item.titulo, item.contenido)
      if (conflicto !== null) {
        await marcarConflictoApunte(item.apunte_id, conflicto.actual)
        continue
      }
      if (esErrorDeRed(error)) {
        return { detenido403: false, errorRed: true }
      }
    }
  }
  return { detenido403: false, errorRed: false }
}

export async function traerCola(): Promise<{ detenido403: boolean; errorRed: boolean }> {
  try {
    const respuesta = await solicitar<RespuestaCola>('/api/cola/?dias=2&limite_nuevas=10')
    await reemplazarCola(respuesta.items)
    await registrarUltimoSync(respuesta.generada_en)
    return { detenido403: false, errorRed: false }
  } catch (error) {
    if (error instanceof ErrorApi && error.estado === 403) {
      return { detenido403: true, errorRed: false }
    }
    if (esErrorDeRed(error)) {
      return { detenido403: false, errorRed: true }
    }
    throw error
  }
}

export async function sincronizarAhora(): Promise<void> {
  if (enCurso) {
    return
  }
  enCurso = true
  estadoSync.value.sincronizando = true
  estadoSync.value.error = ''
  try {
    const envio = await enviarPendientes()
    if (envio.detenido403) {
      cancelarReintento()
      return
    }
    if (envio.errorRed) {
      estadoSync.value.error = 'Sin conexion. Los intentos siguen pendientes.'
      programarReintento()
      return
    }

    const envioApuntes = await enviarApuntesPendientes()
    if (envioApuntes.detenido403) {
      cancelarReintento()
      return
    }
    if (envioApuntes.errorRed) {
      estadoSync.value.error = 'Sin conexion al enviar apuntes pendientes.'
      programarReintento()
      return
    }

    if (envio.ok) {
      const colaResp = await traerCola()
      if (colaResp.detenido403) {
        cancelarReintento()
        return
      }
      if (colaResp.errorRed) {
        estadoSync.value.error = 'Sin conexion al actualizar la cola.'
        programarReintento()
        return
      }
      cancelarReintento()
    }
  } catch (error) {
    estadoSync.value.error =
      error instanceof ErrorApi ? error.detalle : 'Error durante la sincronizacion.'
  } finally {
    await actualizarResumenSync()
    estadoSync.value.sincronizando = false
    enCurso = false
  }
}
