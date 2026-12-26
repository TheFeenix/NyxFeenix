from datetime import datetime
from datetime import timezone as dt_timezone
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

from .models import EstadoDeRepaso
from .registro import crear_planificador


def _normalizar_eventos(eventos) -> list[tuple[datetime, int, str]]:
    normalizados = [
        (
            evento[0].astimezone(dt_timezone.utc),
            evento[1],
            str(evento[2]) if len(evento) > 2 else "",
        )
        for evento in eventos
    ]
    return sorted(normalizados, key=lambda item: (item[0], item[2]))


def reconstruir_estado(
    usuario_id: int,
    actividad_id: int,
    retencion_deseada: Decimal | float,
    eventos,
) -> bool:
    algoritmo = settings.ALGORITMO_PLANIFICADOR
    ordenados = _normalizar_eventos(eventos)
    if not ordenados:
        eliminados, _ = EstadoDeRepaso.objects.filter(
            usuario_id=usuario_id,
            actividad_id=actividad_id,
            algoritmo=algoritmo,
        ).delete()
        return eliminados > 0

    planificador = crear_planificador(algoritmo, retencion_deseada=retencion_deseada)
    estado = planificador.estado_inicial(ordenados[0][0])
    for momento_utc, resultado, _ in ordenados:
        estado = planificador.revisar(estado, resultado, momento_utc)
    proximo = planificador.proximo_repaso(estado).astimezone(dt_timezone.utc)

    existente = EstadoDeRepaso.objects.filter(
        usuario_id=usuario_id,
        actividad_id=actividad_id,
        algoritmo=algoritmo,
    ).first()
    if (
        existente is not None
        and existente.estado == estado
        and existente.proximo_repaso == proximo
        and existente.version_parametros == "default"
    ):
        return False

    ahora = timezone.now()
    if existente is None:
        EstadoDeRepaso.objects.create(
            usuario_id=usuario_id,
            actividad_id=actividad_id,
            algoritmo=algoritmo,
            version_parametros="default",
            estado=estado,
            proximo_repaso=proximo,
            calculado_en=ahora,
        )
    else:
        existente.version_parametros = "default"
        existente.estado = estado
        existente.proximo_repaso = proximo
        existente.calculado_en = ahora
        existente.save(
            update_fields=["version_parametros", "estado", "proximo_repaso", "calculado_en"]
        )
    return True


def vencidas_hasta(usuario_id: int, limite: datetime) -> list[tuple[int, datetime]]:
    filas = EstadoDeRepaso.objects.filter(
        usuario_id=usuario_id,
        algoritmo=settings.ALGORITMO_PLANIFICADOR,
        proximo_repaso__lte=limite,
    ).order_by("proximo_repaso", "actividad_id")
    return [(fila.actividad_id, fila.proximo_repaso) for fila in filas]


def ids_con_estado(usuario_id: int) -> set[int]:
    return set(
        EstadoDeRepaso.objects.filter(
            usuario_id=usuario_id,
            algoritmo=settings.ALGORITMO_PLANIFICADOR,
        ).values_list("actividad_id", flat=True)
    )


def exportar_datos_de_usuario(usuario) -> dict:
    return {
        "estados_repaso": [
            {
                "id": estado.pk,
                "actividad_id": estado.actividad_id,
                "algoritmo": estado.algoritmo,
                "version_parametros": estado.version_parametros,
                "estado": estado.estado,
                "proximo_repaso": estado.proximo_repaso.isoformat(),
                "calculado_en": estado.calculado_en.isoformat(),
            }
            for estado in EstadoDeRepaso.objects.filter(usuario=usuario).order_by("id")
        ]
    }


def borrar_datos_de_usuario(usuario) -> None:
    EstadoDeRepaso.objects.filter(usuario=usuario).delete()
