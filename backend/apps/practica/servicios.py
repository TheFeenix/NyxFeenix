from dataclasses import dataclass
from datetime import datetime

from .models import Actividad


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
