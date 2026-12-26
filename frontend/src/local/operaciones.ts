import type { IntentoEntrada, ItemCola, Apunte } from '@/api/tipos'
import { bd, type RegistroApuntePendiente, type RegistroCola, type RegistroIntentoPendiente } from '@/local/bd'

export async function guardarIntentoLocal(intento: IntentoEntrada): Promise<void> {
  await bd.transaction('rw', bd.intentos_pendientes, bd.cola, async () => {
    await bd.intentos_pendientes.put({
      ...intento,
      estado: 'pendiente',
      motivo_rechazo: null,
    })
    if (intento.resultado >= 2) {
      await bd.cola.delete(intento.actividad)
    }
  })
}

export async function listarPendientes(): Promise<RegistroIntentoPendiente[]> {
  return bd.intentos_pendientes.where('estado').equals('pendiente').sortBy('momento')
}

export async function listarIntentosRechazados(): Promise<RegistroIntentoPendiente[]> {
  const todos = await bd.intentos_pendientes.where('estado').equals('pendiente').toArray()
  return todos.filter((item) => item.motivo_rechazo !== null)
}

export async function marcarRechazoIntento(id: string, motivo: string): Promise<void> {
  await bd.intentos_pendientes.update(id, { motivo_rechazo: motivo })
}

export async function marcarEnviados(ids: string[]): Promise<void> {
  if (ids.length === 0) {
    return
  }
  await bd.transaction('rw', bd.intentos_pendientes, bd.meta, async () => {
    let recienEnviados = 0
    for (const id of ids) {
      const registro = await bd.intentos_pendientes.get(id)
      if (registro && registro.estado !== 'enviado') {
        await bd.intentos_pendientes.update(id, { estado: 'enviado', motivo_rechazo: null })
        recienEnviados += 1
      }
    }
    if (recienEnviados > 0) {
      const meta = await bd.meta.get('total_enviados')
      const actual = typeof meta?.valor === 'number' ? meta.valor : 0
      await bd.meta.put({ clave: 'total_enviados', valor: actual + recienEnviados })
    }
  })
}

export async function reemplazarCola(items: ItemCola[]): Promise<void> {
  await bd.transaction('rw', bd.cola, bd.intentos_pendientes, async () => {
    const pendientes = await bd.intentos_pendientes.where('estado').equals('pendiente').toArray()
    const bloqueadas = new Set(pendientes.map((item) => item.actividad))
    const registros: RegistroCola[] = items
      .filter((item) => !bloqueadas.has(item.actividad.id))
      .map((item) => ({
        actividad_id: item.actividad.id,
        actividad: item.actividad,
        proximo_repaso: item.proximo_repaso,
        nueva: item.nueva,
      }))
    await bd.cola.clear()
    if (registros.length > 0) {
      await bd.cola.bulkPut(registros)
    }
  })
}

export async function listarColaLocal(): Promise<RegistroCola[]> {
  return bd.cola.toArray()
}

export async function siguienteDeCola(ahora: Date): Promise<RegistroCola | null> {
  const todos = await bd.cola.toArray()
  const limiteMs = ahora.getTime()
  const vencidas = todos
    .filter(
      (item) =>
        !item.nueva && item.proximo_repaso !== null && new Date(item.proximo_repaso).getTime() <= limiteMs,
    )
    .sort((a, b) => {
      const ta = new Date(a.proximo_repaso ?? '').getTime()
      const tb = new Date(b.proximo_repaso ?? '').getTime()
      return ta !== tb ? ta - tb : a.actividad_id - b.actividad_id
    })
  const primeraVencida = vencidas[0]
  if (primeraVencida !== undefined) {
    return primeraVencida
  }
  const nuevas = todos
    .filter((item) => item.nueva)
    .sort((a, b) => a.actividad_id - b.actividad_id)
  return nuevas[0] ?? null
}

export async function contarPendientes(): Promise<number> {
  return bd.intentos_pendientes.where('estado').equals('pendiente').count()
}

export async function obtenerMetaSync(): Promise<{
  ultimo_sync: string | null
  total_enviados: number
}> {
  const ultimo = await bd.meta.get('ultimo_sync')
  const total = await bd.meta.get('total_enviados')
  return {
    ultimo_sync: typeof ultimo?.valor === 'string' ? ultimo.valor : null,
    total_enviados: typeof total?.valor === 'number' ? total.valor : 0,
  }
}

export async function registrarUltimoSync(fechaIso: string): Promise<void> {
  await bd.meta.put({ clave: 'ultimo_sync', valor: fechaIso })
}

export async function guardarApuntePendiente(entrada: {
  apunte_id: number
  titulo: string
  contenido: string
  version_base: number
}): Promise<void> {
  await bd.apuntes_pendientes.put({
    ...entrada,
    conflicto: null,
  })
}

export async function listarApuntesPendientes(): Promise<RegistroApuntePendiente[]> {
  return bd.apuntes_pendientes.toArray()
}

export async function marcarConflictoApunte(apunteId: number, actual: Apunte): Promise<void> {
  await bd.apuntes_pendientes.update(apunteId, { conflicto: actual })
}

export async function eliminarApuntePendiente(apunteId: number): Promise<void> {
  await bd.apuntes_pendientes.delete(apunteId)
}

export async function limpiarTodoLocal(): Promise<void> {
  await bd.transaction(
    'rw',
    bd.cola,
    bd.intentos_pendientes,
    bd.apuntes_pendientes,
    bd.meta,
    async () => {
      await bd.cola.clear()
      await bd.intentos_pendientes.clear()
      await bd.apuntes_pendientes.clear()
      await bd.meta.clear()
    },
  )
}
