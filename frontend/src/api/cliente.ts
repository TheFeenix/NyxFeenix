export class ErrorApi extends Error {
  codigo: string
  detalle: string
  estado: number
  cuerpo: unknown

  constructor(codigo: string, detalle: string, estado: number, cuerpo: unknown) {
    super(detalle)
    this.name = 'ErrorApi'
    this.codigo = codigo
    this.detalle = detalle
    this.estado = estado
    this.cuerpo = cuerpo
  }
}

export type ManejadorNoAutorizado = () => void

let manejador403: ManejadorNoAutorizado | null = null

export function registrarManejador403(manejador: ManejadorNoAutorizado | null): void {
  manejador403 = manejador
}

export function leerCookie(nombre: string): string | null {
  if (typeof document === 'undefined' || !document.cookie) {
    return null
  }
  const prefijo = `${nombre}=`
  for (const parte of document.cookie.split(';')) {
    const limpia = parte.trim()
    if (limpia.startsWith(prefijo)) {
      return decodeURIComponent(limpia.slice(prefijo.length))
    }
  }
  return null
}

const METODOS_SEGUROS = new Set(['GET', 'HEAD', 'OPTIONS'])

function extraerCampoTexto(cuerpo: unknown, clave: string): string | null {
  if (typeof cuerpo === 'object' && cuerpo !== null && clave in cuerpo) {
    const valor = (cuerpo as Record<string, unknown>)[clave]
    if (typeof valor === 'string') {
      return valor
    }
  }
  return null
}

export async function solicitar<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const metodo = (opciones.method ?? 'GET').toUpperCase()
  const headers = new Headers(opciones.headers)

  if (opciones.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (!METODOS_SEGUROS.has(metodo)) {
    const token = leerCookie('csrftoken')
    if (token !== null) {
      headers.set('X-CSRFToken', token)
    }
  }

  const respuesta = await fetch(ruta, {
    ...opciones,
    method: metodo,
    headers,
    credentials: 'same-origin',
  })

  if (respuesta.status === 204) {
    return undefined as T
  }

  const texto = await respuesta.text()
  let cuerpo: unknown = null
  if (texto.length > 0) {
    try {
      cuerpo = JSON.parse(texto) as unknown
    } catch {
      cuerpo = texto
    }
  }

  if (!respuesta.ok) {
    if (respuesta.status === 403 && manejador403 !== null) {
      manejador403()
    }
    const codigo = extraerCampoTexto(cuerpo, 'codigo') ?? 'error_api'
    const detalle =
      extraerCampoTexto(cuerpo, 'detalle') ??
      extraerCampoTexto(cuerpo, 'detail') ??
      (respuesta.statusText || 'Error de la API')
    throw new ErrorApi(codigo, detalle, respuesta.status, cuerpo)
  }

  return cuerpo as T
}
