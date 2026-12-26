from dataclasses import dataclass
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction

from apps.conocimiento.servicios import listar_temas, obtener_tema
from apps.planificacion.servicios import (
    ids_con_estado,
    reconstruir_estado,
    vencidas_hasta,
)

from .models import Actividad, Intento
from .serializers import IntentoLoteItemSerializer


@dataclass(frozen=True)
class ActividadDTO:
    id: int
    tema_id: int
    tipo: str
    enunciado: str
    respuesta_esperada: str
    criterios: str
    estado: str
    apunte_origen_id: int | None
    creado: datetime


def _a_dto(actividad: Actividad) -> ActividadDTO:
    return ActividadDTO(
        id=actividad.pk,
        tema_id=actividad.tema_id,
        tipo=actividad.tipo,
        enunciado=actividad.enunciado,
        respuesta_esperada=actividad.respuesta_esperada,
        criterios=actividad.criterios,
        estado=actividad.estado,
        apunte_origen_id=actividad.apunte_origen_id,
        creado=actividad.creado,
    )


def obtener_actividad(usuario, actividad_id: int) -> ActividadDTO | None:
    actividad = Actividad.objects.filter(usuario=usuario, pk=actividad_id).first()
    if actividad is None:
        return None
    return _a_dto(actividad)


def listar_actividades(usuario, tema_id: int | None = None) -> list[ActividadDTO]:
    qs = Actividad.objects.filter(usuario=usuario)
    if tema_id is not None:
        qs = qs.filter(tema_id=tema_id)
    return [_a_dto(actividad) for actividad in qs]


def reconstruir_estado_de_actividad(usuario, actividad_id: int) -> bool:
    actividad = Actividad.objects.filter(usuario=usuario, pk=actividad_id).first()
    if actividad is None:
        return False
    tema = obtener_tema(usuario, actividad.tema_id)
    retencion = tema.retencion_deseada if tema is not None else Decimal("0.90")
    eventos = list(
        Intento.objects.filter(usuario=usuario, actividad_id=actividad_id).values_list(
            "momento",
            "resultado",
            "id",
        )
    )
    return reconstruir_estado(usuario.pk, actividad_id, retencion, eventos)


def reconstruir_todos_los_estados() -> int:
    cambiados = 0
    retenciones_por_usuario: dict[int, dict[int, Decimal]] = {}
    for actividad in Actividad.objects.select_related("usuario").order_by("id"):
        if actividad.usuario_id not in retenciones_por_usuario:
            retenciones_por_usuario[actividad.usuario_id] = {
                tema.id: tema.retencion_deseada for tema in listar_temas(actividad.usuario)
            }
        retencion = retenciones_por_usuario[actividad.usuario_id].get(
            actividad.tema_id,
            Decimal("0.90"),
        )
        eventos = list(
            Intento.objects.filter(
                usuario_id=actividad.usuario_id,
                actividad_id=actividad.pk,
            ).values_list("momento", "resultado", "id")
        )
        if reconstruir_estado(actividad.usuario_id, actividad.pk, retencion, eventos):
            cambiados += 1
    return cambiados


def _intento_coincide(existente: Intento, usuario_id: int, datos: dict) -> bool:
    if existente.usuario_id != usuario_id:
        return False
    return (
        existente.actividad_id == datos["actividad_id"]
        and existente.momento.astimezone(dt_timezone.utc)
        == datos["momento"].astimezone(dt_timezone.utc)
        and existente.respuesta == datos["respuesta"]
        and existente.resultado == datos["resultado"]
        and existente.confianza_previa == datos["confianza_previa"]
        and existente.tiempo_ms == datos["tiempo_ms"]
        and existente.nivel_ayuda == datos["nivel_ayuda"]
        and existente.tipo_error == datos["tipo_error"]
        and existente.sesion == datos["sesion"]
    )


def _motivo_de_error(errores: dict) -> str:
    return "; ".join(f"{campo}: {valor[0]}" for campo, valor in errores.items())


def registrar_lote(usuario, intentos: list, contexto_request=None) -> dict:
    aceptados: list[str] = []
    duplicados: list[str] = []
    rechazados: list[dict] = []
    actividades_afectadas: set[int] = set()
    contexto = {"request": contexto_request} if contexto_request is not None else {}

    for item in intentos:
        raw_id = item.get("id") if isinstance(item, dict) else None
        serializer = IntentoLoteItemSerializer(data=item, context=contexto)
        if not serializer.is_valid():
            rechazados.append(
                {
                    "id": str(raw_id) if raw_id is not None else None,
                    "motivo": _motivo_de_error(serializer.errors),
                }
            )
            continue

        datos = dict(serializer.validated_data)
        intento_id = datos["id"]
        try:
            with transaction.atomic():
                existente = Intento.objects.filter(pk=intento_id).first()
                if existente is not None:
                    if _intento_coincide(existente, usuario.pk, datos):
                        duplicados.append(str(intento_id))
                    else:
                        rechazados.append(
                            {
                                "id": str(intento_id),
                                "motivo": "conflicto_con_intento_existente",
                            }
                        )
                    continue
                Intento.objects.create(usuario=usuario, **datos)
        except (DjangoValidationError, IntegrityError):
            existente = Intento.objects.filter(pk=intento_id).first()
            if existente is not None and _intento_coincide(existente, usuario.pk, datos):
                duplicados.append(str(intento_id))
            else:
                rechazados.append(
                    {
                        "id": str(intento_id),
                        "motivo": "conflicto_con_intento_existente",
                    }
                )
            continue

        aceptados.append(str(intento_id))
        actividades_afectadas.add(datos["actividad_id"])

    for actividad_id in sorted(actividades_afectadas):
        reconstruir_estado_de_actividad(usuario, actividad_id)

    return {
        "aceptados": aceptados,
        "duplicados": duplicados,
        "rechazados": rechazados,
    }


def cola(
    usuario,
    ahora: datetime,
    dias_adelante: int = 2,
    limite_nuevas: int = 10,
) -> list[dict]:
    temas_activos = {tema.id for tema in listar_temas(usuario) if not tema.archivado}
    actividades = {
        actividad.pk: actividad
        for actividad in Actividad.objects.filter(
            usuario=usuario,
            estado=Actividad.Estado.APROBADA,
            tema_id__in=temas_activos,
        ).order_by("id")
    }
    limite = ahora + timedelta(days=dias_adelante)
    vencidas = vencidas_hasta(usuario.pk, limite)
    con_estado = ids_con_estado(usuario.pk)

    items: list[dict] = []
    for actividad_id, proximo in vencidas:
        if actividad_id in actividades:
            items.append(
                {
                    "actividad": actividades[actividad_id],
                    "proximo_repaso": proximo,
                    "nueva": False,
                }
            )

    nuevas = [
        actividad
        for actividad_id, actividad in actividades.items()
        if actividad_id not in con_estado
    ][:limite_nuevas]
    for actividad in nuevas:
        items.append(
            {
                "actividad": actividad,
                "proximo_repaso": None,
                "nueva": True,
            }
        )
    return items


def intentos_para_metricas(usuario, tema_id: int | None = None) -> list[dict]:
    qs = Intento.objects.filter(usuario=usuario).select_related("actividad")
    if tema_id is not None:
        qs = qs.filter(actividad__tema_id=tema_id)
    qs = qs.order_by("actividad_id", "momento", "id")
    return [
        {
            "id": str(intento.id),
            "actividad_id": intento.actividad_id,
            "enunciado": intento.actividad.enunciado,
            "momento": intento.momento,
            "resultado": intento.resultado,
            "confianza_previa": intento.confianza_previa,
            "tipo_error": intento.tipo_error,
        }
        for intento in qs
    ]


def exportar_datos_de_usuario(usuario) -> dict:
    return {
        "actividades": [
            {
                "id": actividad.pk,
                "tema_id": actividad.tema_id,
                "tipo": actividad.tipo,
                "enunciado": actividad.enunciado,
                "respuesta_esperada": actividad.respuesta_esperada,
                "criterios": actividad.criterios,
                "estado": actividad.estado,
                "apunte_origen_id": actividad.apunte_origen_id,
                "creado": actividad.creado.isoformat(),
            }
            for actividad in Actividad.objects.filter(usuario=usuario).order_by("id")
        ],
        "intentos": [
            {
                "id": str(intento.id),
                "actividad_id": intento.actividad_id,
                "momento": intento.momento.isoformat(),
                "respuesta": intento.respuesta,
                "resultado": intento.resultado,
                "confianza_previa": intento.confianza_previa,
                "tiempo_ms": intento.tiempo_ms,
                "nivel_ayuda": intento.nivel_ayuda,
                "tipo_error": intento.tipo_error,
                "sesion": str(intento.sesion),
                "recibido_en": intento.recibido_en.isoformat(),
            }
            for intento in Intento.objects.filter(usuario=usuario).order_by("momento", "id")
        ],
    }


def borrar_datos_de_usuario(usuario) -> None:
    Intento.objects.filter(usuario=usuario).delete()
    Actividad.objects.filter(usuario=usuario).delete()
