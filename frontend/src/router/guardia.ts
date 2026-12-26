export interface EstadoGuardiaSesion {
  autenticado: boolean
  inicializado: boolean
  cargarSesion: () => Promise<void>
}

export async function evaluarGuardia(
  destinoPath: string,
  sesion: EstadoGuardiaSesion,
): Promise<string | true> {
  if (!sesion.inicializado) {
    try {
      await sesion.cargarSesion()
    } catch {
      return destinoPath === '/login' ? true : '/login'
    }
  }
  if (!sesion.autenticado && destinoPath !== '/login') {
    return '/login'
  }
  if (sesion.autenticado && destinoPath === '/login') {
    return '/'
  }
  return true
}
