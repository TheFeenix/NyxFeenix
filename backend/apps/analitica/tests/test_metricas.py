import uuid
from datetime import datetime, timedelta, timezone

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.conocimiento.models import Tema
from apps.practica.models import Actividad, Intento

pytestmark = pytest.mark.django_db


@pytest.fixture
def usuario_uno():
    return get_user_model().objects.create_user(username="uno", password="clave-segura-123")


@pytest.fixture
def usuario_dos():
    return get_user_model().objects.create_user(username="dos", password="clave-segura-123")


def cliente_autenticado(usuario):
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


def crear_intento(usuario, actividad, momento, resultado, confianza_previa=None, tipo_error=None):
    return Intento.objects.create(
        id=uuid.uuid4(),
        usuario=usuario,
        actividad=actividad,
        momento=momento,
        respuesta="r",
        resultado=resultado,
        confianza_previa=confianza_previa,
        tiempo_ms=1000,
        nivel_ayuda=0,
        tipo_error=tipo_error,
        sesion=uuid.uuid4(),
    )


def test_resumen_sin_datos_devuelve_ceros(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    resp = cliente.get("/api/metricas/resumen/")
    assert resp.status_code == 200
    assert resp.json() == {
        "retencion_diferida": {
            "1": {"tasa": 0.0, "casos": 0},
            "7": {"tasa": 0.0, "casos": 0},
            "30": {"tasa": 0.0, "casos": 0},
        },
        "calibracion": {
            str(nivel): {"tasa": 0.0, "casos": 0}
            for nivel in range(1, 6)
        },
        "errores_recurrentes": [],
    }


def test_resumen_calculado_a_mano_y_filtro_tema(usuario_uno):
    tema_a = Tema.objects.create(usuario=usuario_uno, nombre="A")
    tema_b = Tema.objects.create(usuario=usuario_uno, nombre="B")
    act_a = Actividad.objects.create(
        usuario=usuario_uno,
        tema=tema_a,
        tipo="pregunta_respuesta",
        enunciado="Act A",
        respuesta_esperada="R",
    )
    act_b = Actividad.objects.create(
        usuario=usuario_uno,
        tema=tema_b,
        tipo="pregunta_respuesta",
        enunciado="Act B",
        respuesta_esperada="R",
    )
    base = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    crear_intento(usuario_uno, act_a, base, 3, confianza_previa=4)
    crear_intento(usuario_uno, act_a, base + timedelta(days=2), 1, 4, "conceptual")
    crear_intento(usuario_uno, act_a, base + timedelta(days=10), 3, 2)
    crear_intento(usuario_uno, act_a, base + timedelta(days=45), 1, 2, "conceptual")
    crear_intento(usuario_uno, act_b, base, 2, 5, "descuido")
    crear_intento(usuario_uno, act_b, base + timedelta(days=1), 4, 5)

    cliente = cliente_autenticado(usuario_uno)
    todo = cliente.get("/api/metricas/resumen/").json()
    assert todo["retencion_diferida"] == {
        "1": {"tasa": 0.5, "casos": 4},
        "7": {"tasa": 0.5, "casos": 2},
        "30": {"tasa": 0.0, "casos": 1},
    }
    assert todo["calibracion"] == {
        "1": {"tasa": 0.0, "casos": 0},
        "2": {"tasa": 0.5, "casos": 2},
        "3": {"tasa": 0.0, "casos": 0},
        "4": {"tasa": 0.5, "casos": 2},
        "5": {"tasa": 1.0, "casos": 2},
    }
    assert todo["errores_recurrentes"] == [
        {
            "actividad_id": act_a.pk,
            "enunciado": "Act A",
            "conteos": {"conceptual": 2},
        }
    ]

    solo_a = cliente.get("/api/metricas/resumen/", {"tema": tema_a.pk}).json()
    assert solo_a["retencion_diferida"]["1"]["casos"] == 3
    assert solo_a["retencion_diferida"]["1"]["tasa"] == pytest.approx(1 / 3)
    assert solo_a["calibracion"]["5"] == {"tasa": 0.0, "casos": 0}
    assert len(solo_a["errores_recurrentes"]) == 1


def test_tema_inexistente_o_ajeno_responde_404(usuario_uno, usuario_dos):
    tema_dos = Tema.objects.create(usuario=usuario_dos, nombre="Ajeno")
    cliente = cliente_autenticado(usuario_uno)
    assert cliente.get("/api/metricas/resumen/", {"tema": 999999}).status_code == 404
    assert cliente.get("/api/metricas/resumen/", {"tema": tema_dos.pk}).status_code == 404
    assert cliente.get("/api/metricas/resumen/", {"tema": "abc"}).status_code == 400


def test_sin_sesion_responde_403():
    assert APIClient().get("/api/metricas/resumen/").status_code == 403
