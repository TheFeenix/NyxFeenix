import Dexie, { type Table } from 'dexie'

import type { Actividad, Apunte, IntentoEntrada } from '@/api/tipos'

export interface RegistroCola {
  actividad_id: number
  actividad: Actividad
  proximo_repaso: string | null
  nueva: boolean
}

export interface RegistroIntentoPendiente extends IntentoEntrada {
  estado: 'pendiente' | 'enviado'
  motivo_rechazo: string | null
}

export interface RegistroApuntePendiente {
  apunte_id: number
  titulo: string
  contenido: string
  version_base: number
  conflicto: Apunte | null
}

export interface RegistroMeta {
  clave: 'ultimo_sync' | 'total_enviados'
  valor: string | number | null
}

export class BaseLocal extends Dexie {
  cola!: Table<RegistroCola, number>
  intentos_pendientes!: Table<RegistroIntentoPendiente, string>
  apuntes_pendientes!: Table<RegistroApuntePendiente, number>
  meta!: Table<RegistroMeta, string>

  constructor() {
    super('sistema_aprendizaje_local')
    this.version(1).stores({
      cola: 'actividad_id, proximo_repaso',
      intentos_pendientes: 'id, actividad, estado, momento',
      apuntes_pendientes: 'apunte_id',
      meta: 'clave',
    })
  }
}

export const bd = new BaseLocal()
