from collections import Counter, defaultdict
from datetime import timedelta

from apps.practica.servicios import intentos_para_metricas


def calcular_resumen(usuario, tema_id: int | None = None) -> dict:
    filas = sorted(
        intentos_para_metricas(usuario, tema_id=tema_id),
        key=lambda fila: (fila["actividad_id"], fila["momento"], fila["id"]),
    )
    retencion = {dias: {"aciertos": 0, "total": 0} for dias in (1, 7, 30)}
    calibracion = {nivel: {"aciertos": 0, "total": 0} for nivel in range(1, 6)}
    errores_por_actividad: dict[int, Counter] = defaultdict(Counter)
    enunciados: dict[int, str] = {}
    ultimo_momento = {}

    for fila in filas:
        actividad_id = fila["actividad_id"]
        enunciados[actividad_id] = fila["enunciado"]
        momento = fila["momento"]
        acierto = fila["resultado"] >= 2

        if actividad_id in ultimo_momento:
            delta = momento - ultimo_momento[actividad_id]
            for dias in (1, 7, 30):
                if delta >= timedelta(days=dias):
                    retencion[dias]["total"] += 1
                    if acierto:
                        retencion[dias]["aciertos"] += 1
        ultimo_momento[actividad_id] = momento

        confianza = fila["confianza_previa"]
        if confianza in calibracion:
            calibracion[confianza]["total"] += 1
            if acierto:
                calibracion[confianza]["aciertos"] += 1

        tipo_error = fila["tipo_error"]
        if tipo_error is not None:
            errores_por_actividad[actividad_id][tipo_error] += 1

    errores_recurrentes = []
    for actividad_id in sorted(errores_por_actividad):
        conteos = {
            tipo: cantidad
            for tipo, cantidad in sorted(errores_por_actividad[actividad_id].items())
            if cantidad >= 2
        }
        if conteos:
            errores_recurrentes.append(
                {
                    "actividad_id": actividad_id,
                    "enunciado": enunciados[actividad_id],
                    "conteos": conteos,
                }
            )

    return {
        "retencion_diferida": {
            str(dias): {
                "tasa": datos["aciertos"] / datos["total"] if datos["total"] > 0 else 0.0,
                "casos": datos["total"],
            }
            for dias, datos in retencion.items()
        },
        "calibracion": {
            str(nivel): {
                "tasa": datos["aciertos"] / datos["total"] if datos["total"] > 0 else 0.0,
                "casos": datos["total"],
            }
            for nivel, datos in calibracion.items()
        },
        "errores_recurrentes": errores_recurrentes,
    }
