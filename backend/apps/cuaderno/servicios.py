from dataclasses import dataclass
from datetime import datetime

from django.db import transaction

from .models import Apunte, VersionApunte


@dataclass(frozen=True)
class ApunteDTO:
    id: int
    tema_id: int
    titulo: str
    contenido: str
    version: int
    privado: bool
    creado: datetime
    modificado: datetime


class ConflictoDeVersionError(Exception):
    def __init__(self, actual: Apunte):
        super().__init__("Conflicto de version")
        self.actual = actual


def _a_dto(apunte: Apunte) -> ApunteDTO:
    return ApunteDTO(
        id=apunte.pk,
        tema_id=apunte.tema_id,
        titulo=apunte.titulo,
        contenido=apunte.contenido,
        version=apunte.version,
        privado=apunte.privado,
        creado=apunte.creado,
        modificado=apunte.modificado,
    )


def obtener_apunte(usuario, apunte_id: int) -> ApunteDTO | None:
    apunte = Apunte.objects.filter(usuario=usuario, pk=apunte_id).first()
    if apunte is None:
        return None
    return _a_dto(apunte)


def listar_apuntes(usuario, tema_id: int | None = None) -> list[ApunteDTO]:
    qs = Apunte.objects.filter(usuario=usuario)
    if tema_id is not None:
        qs = qs.filter(tema_id=tema_id)
    return [_a_dto(apunte) for apunte in qs]


def crear_apunte(
    usuario,
    tema_id: int,
    titulo: str,
    contenido: str = "",
    privado: bool = False,
) -> Apunte:
    with transaction.atomic():
        apunte = Apunte.objects.create(
            usuario=usuario,
            tema_id=tema_id,
            titulo=titulo,
            contenido=contenido,
            version=1,
            privado=privado,
        )
        VersionApunte.objects.create(
            apunte=apunte,
            version=1,
            contenido=contenido,
        )
    return apunte


def actualizar_apunte(
    usuario,
    apunte_id: int,
    version_base: int,
    campos: dict,
) -> Apunte:
    with transaction.atomic():
        actual = Apunte.objects.select_for_update().get(usuario=usuario, pk=apunte_id)
        if actual.version != version_base:
            raise ConflictoDeVersionError(actual)
        for campo in ("tema_id", "titulo", "contenido", "privado"):
            if campo in campos:
                setattr(actual, campo, campos[campo])
        actual.version += 1
        actual.save()
        VersionApunte.objects.create(
            apunte=actual,
            version=actual.version,
            contenido=actual.contenido,
        )
    return actual


def exportar_datos_de_usuario(usuario) -> dict:
    return {
        "apuntes": [
            {
                "id": apunte.pk,
                "tema_id": apunte.tema_id,
                "titulo": apunte.titulo,
                "contenido": apunte.contenido,
                "version": apunte.version,
                "privado": apunte.privado,
                "creado": apunte.creado.isoformat(),
                "modificado": apunte.modificado.isoformat(),
            }
            for apunte in Apunte.objects.filter(usuario=usuario).order_by("id")
        ],
        "versiones": [
            {
                "id": version.pk,
                "apunte_id": version.apunte_id,
                "version": version.version,
                "contenido": version.contenido,
                "fecha": version.fecha.isoformat(),
            }
            for version in VersionApunte.objects.filter(apunte__usuario=usuario).order_by(
                "apunte_id",
                "version",
            )
        ],
    }


def borrar_datos_de_usuario(usuario) -> None:
    VersionApunte.objects.filter(apunte__usuario=usuario).delete()
    Apunte.objects.filter(usuario=usuario).delete()
