from django.db import transaction

from apps.conocimiento.servicios import (
    borrar_datos_de_usuario as borrar_conocimiento,
)
from apps.conocimiento.servicios import (
    exportar_datos_de_usuario as exportar_conocimiento,
)
from apps.cuaderno.servicios import (
    borrar_datos_de_usuario as borrar_cuaderno,
)
from apps.cuaderno.servicios import (
    exportar_datos_de_usuario as exportar_cuaderno,
)
from apps.planificacion.servicios import (
    borrar_datos_de_usuario as borrar_planificacion,
)
from apps.planificacion.servicios import (
    exportar_datos_de_usuario as exportar_planificacion,
)
from apps.practica.servicios import (
    borrar_datos_de_usuario as borrar_practica,
)
from apps.practica.servicios import (
    exportar_datos_de_usuario as exportar_practica,
)


def exportar_datos_de_usuario(usuario) -> dict:
    datos: dict = {}
    datos.update(exportar_conocimiento(usuario))
    datos.update(exportar_cuaderno(usuario))
    datos.update(exportar_practica(usuario))
    datos.update(exportar_planificacion(usuario))
    return datos


def borrar_datos_de_usuario(usuario) -> None:
    with transaction.atomic():
        borrar_planificacion(usuario)
        borrar_practica(usuario)
        borrar_cuaderno(usuario)
        borrar_conocimiento(usuario)
