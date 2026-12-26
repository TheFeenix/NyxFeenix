from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from .models import Tema


@dataclass(frozen=True)
class TemaDTO:
    id: int
    nombre: str
    objetivo: str
    fecha_objetivo: date | None
    retencion_deseada: Decimal
    archivado: bool
    creado: datetime


def _a_dto(tema: Tema) -> TemaDTO:
    return TemaDTO(
        id=tema.pk,
        nombre=tema.nombre,
        objetivo=tema.objetivo,
        fecha_objetivo=tema.fecha_objetivo,
        retencion_deseada=tema.retencion_deseada,
        archivado=tema.archivado,
        creado=tema.creado,
    )


def obtener_tema(usuario, tema_id: int) -> TemaDTO | None:
    tema = Tema.objects.filter(usuario=usuario, pk=tema_id).first()
    if tema is None:
        return None
    return _a_dto(tema)


def listar_temas(usuario) -> list[TemaDTO]:
    return [_a_dto(tema) for tema in Tema.objects.filter(usuario=usuario)]
