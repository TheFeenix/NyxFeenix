import type { RegistroCola } from '@/local/bd'

export interface ResumenSesion {
  respondidas: number
  otraVez: number
  dificil: number
  bien: number
  facil: number
}

export function ordenarColaSesion(items: RegistroCola[], ahora: Date): RegistroCola[] {
  const limiteMs = ahora.getTime()
  const vencidas = items
    .filter(
      (item) =>
        !item.nueva &&
        item.proximo_repaso !== null &&
        new Date(item.proximo_repaso).getTime() <= limiteMs,
    )
    .sort((a, b) => {
      const ta = new Date(a.proximo_repaso ?? '').getTime()
      const tb = new Date(b.proximo_repaso ?? '').getTime()
      return ta !== tb ? ta - tb : a.actividad_id - b.actividad_id
    })
  const nuevas = items
    .filter((item) => item.nueva)
    .sort((a, b) => a.actividad_id - b.actividad_id)
  return [...vencidas, ...nuevas]
}

export function aplicarResultadoACola(
  colaActual: RegistroCola[],
  resultado: 1 | 2 | 3 | 4,
): RegistroCola[] {
  const actual = colaActual[0]
  const resto = colaActual.slice(1)
  if (actual === undefined) {
    return []
  }
  if (resultado === 1) {
    return [...resto, actual]
  }
  return resto
}

export function calcularResumenSesion(resultados: Array<1 | 2 | 3 | 4>): ResumenSesion {
  const resumen: ResumenSesion = {
    respondidas: resultados.length,
    otraVez: 0,
    dificil: 0,
    bien: 0,
    facil: 0,
  }
  for (const resultado of resultados) {
    if (resultado === 1) {
      resumen.otraVez += 1
    } else if (resultado === 2) {
      resumen.dificil += 1
    } else if (resultado === 3) {
      resumen.bien += 1
    } else {
      resumen.facil += 1
    }
  }
  return resumen
}
