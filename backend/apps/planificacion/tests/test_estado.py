import ast
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model

from apps.conocimiento.models import Tema
from apps.planificacion.models import EstadoDeRepaso
from apps.planificacion.servicios import (
    ids_con_estado,
    reconstruir_estado,
    vencidas_hasta,
)
from apps.practica.models import Actividad

pytestmark = pytest.mark.django_db


@pytest.fixture
def usuario():
    return get_user_model().objects.create_user(username="uno", password="clave-segura-123")


@pytest.fixture
def actividad(usuario):
    tema = Tema.objects.create(usuario=usuario, nombre="Calculo")
    return Actividad.objects.create(
        usuario=usuario,
        tema=tema,
        tipo="pregunta_respuesta",
        enunciado="Q",
        respuesta_esperada="A",
    )


def test_reconstruir_estado_independiente_del_orden_y_empate_estable(usuario, actividad):
    t1 = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    t2 = t1 + timedelta(days=5)
    id_a = uuid.UUID("00000000-0000-0000-0000-000000000001")
    id_b = uuid.UUID("00000000-0000-0000-0000-000000000002")
    id_c = uuid.UUID("00000000-0000-0000-0000-000000000003")

    eventos_orden_uno = [(t1, 4, id_a), (t1, 1, id_b), (t2, 3, id_c)]
    eventos_orden_dos = [(t2, 3, id_c), (t1, 1, id_b), (t1, 4, id_a)]

    assert reconstruir_estado(usuario.pk, actividad.pk, Decimal("0.90"), eventos_orden_uno)
    estado_uno = EstadoDeRepaso.objects.get(usuario=usuario, actividad=actividad)
    datos_uno = (estado_uno.estado, estado_uno.proximo_repaso)

    assert not reconstruir_estado(usuario.pk, actividad.pk, Decimal("0.90"), eventos_orden_dos)
    estado_dos = EstadoDeRepaso.objects.get(usuario=usuario, actividad=actividad)
    assert (estado_dos.estado, estado_dos.proximo_repaso) == datos_uno


def test_reconstruir_estado_sin_eventos_borra_estado_previo(usuario, actividad):
    t1 = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    assert reconstruir_estado(usuario.pk, actividad.pk, Decimal("0.90"), [(t1, 3, uuid.uuid4())])
    assert EstadoDeRepaso.objects.count() == 1
    assert reconstruir_estado(usuario.pk, actividad.pk, Decimal("0.90"), [])
    assert EstadoDeRepaso.objects.count() == 0
    assert not reconstruir_estado(usuario.pk, actividad.pk, Decimal("0.90"), [])


def test_vencidas_hasta_y_ids_con_estado_filtran_por_algoritmo(usuario, actividad, settings):
    ahora = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    EstadoDeRepaso.objects.create(
        usuario=usuario,
        actividad=actividad,
        algoritmo=settings.ALGORITMO_PLANIFICADOR,
        estado={"ok": True},
        proximo_repaso=ahora,
    )
    EstadoDeRepaso.objects.create(
        usuario=usuario,
        actividad=actividad,
        algoritmo="otro",
        estado={"ok": True},
        proximo_repaso=ahora - timedelta(days=1),
    )

    vencidas = vencidas_hasta(usuario.pk, ahora + timedelta(days=1))
    assert vencidas == [(actividad.pk, ahora)]
    assert ids_con_estado(usuario.pk) == {actividad.pk}
    assert vencidas_hasta(usuario.pk, ahora - timedelta(minutes=1)) == []


def test_planificacion_no_importa_practica():
    carpeta = Path(__file__).resolve().parents[1]
    for ruta in carpeta.glob("*.py"):
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Import):
                for alias in nodo.names:
                    assert not alias.name.startswith("apps.practica")
            if isinstance(nodo, ast.ImportFrom) and nodo.module:
                assert not nodo.module.startswith("apps.practica")
