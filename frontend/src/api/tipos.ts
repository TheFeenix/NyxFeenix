export interface RespuestaSesion {
  autenticado: boolean
  usuario: string | null
}

export interface RespuestaPaginada<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface Tema {
  id: number
  nombre: string
  objetivo: string
  fecha_objetivo: string | null
  retencion_deseada: string
  archivado: boolean
  creado: string
}

export interface Apunte {
  id: number
  tema: number
  titulo: string
  contenido: string
  version: number
  privado: boolean
  creado: string
  modificado: string
}

export interface VersionApunte {
  id: number
  version: number
  contenido: string
  fecha: string
}

export type TipoActividad = 'pregunta_respuesta' | 'completar' | 'respuesta_libre'

export type EstadoActividad = 'candidata' | 'aprobada' | 'archivada'

export interface Actividad {
  id: number
  tema: number
  tipo: TipoActividad
  enunciado: string
  respuesta_esperada: string
  criterios: string
  estado: EstadoActividad
  apunte_origen: number | null
  creado: string
}

export type TipoErrorIntento = 'conceptual' | 'procedimental' | 'descuido'

export interface IntentoEntrada {
  id: string
  actividad: number
  momento: string
  respuesta: string
  resultado: 1 | 2 | 3 | 4
  confianza_previa: 1 | 2 | 3 | 4 | 5 | null
  tiempo_ms: number
  nivel_ayuda: 0 | 1 | 2 | 3
  tipo_error: TipoErrorIntento | null
  sesion: string
}

export interface RespuestaLote {
  aceptados: string[]
  duplicados: string[]
  rechazados: Array<{ id: string | null; motivo: string }>
}

export interface ItemCola {
  actividad: Actividad
  proximo_repaso: string | null
  nueva: boolean
}

export interface RespuestaCola {
  generada_en: string
  items: ItemCola[]
}

export interface TasaCasos {
  tasa: number
  casos: number
}

export interface ErrorRecurrente {
  actividad_id: number
  enunciado: string
  conteos: Record<string, number>
}

export interface ResumenMetricas {
  retencion_diferida: Record<string, TasaCasos>
  calibracion: Record<string, TasaCasos>
  errores_recurrentes: ErrorRecurrente[]
}
