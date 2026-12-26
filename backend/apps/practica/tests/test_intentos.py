import uuid
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework.test import APIClient

from apps.practica.models import Intento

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


def crear_actividad(cliente):
    tema = cliente.post("/api/temas/", {"nombre": "Calculo"}, format="json").json()
    return cliente.post(
        "/api/actividades/",
        {
            "tema": tema["id"],
            "tipo": "pregunta_respuesta",
            "enunciado": "Derivada de sen(x)?",
            "respuesta_esperada": "cos(x)",
        },
        format="json",
    ).json()["id"]


def payload_intento(actividad_id, **extra):
    base = {
        "id": str(uuid.uuid4()),
        "actividad": actividad_id,
        "momento": timezone.now().isoformat(),
        "respuesta": "cos(x)",
        "resultado": 3,
        "confianza_previa": 4,
        "tiempo_ms": 1500,
        "nivel_ayuda": 0,
        "tipo_error": None,
        "sesion": str(uuid.uuid4()),
    }
    base.update(extra)
    return base


def test_crear_y_listar_intento(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    actividad_id = crear_actividad(cliente)
    datos = payload_intento(actividad_id)

    resp = cliente.post("/api/intentos/", datos, format="json")
    assert resp.status_code == 201
    assert resp.json()["id"] == datos["id"]

    lista = cliente.get("/api/intentos/")
    assert lista.status_code == 200
    assert [item["id"] for item in lista.json()["results"]] == [datos["id"]]


def test_reenviar_mismo_id_no_crea_segundo_intento(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    actividad_id = crear_actividad(cliente)
    datos = payload_intento(actividad_id)

    assert cliente.post("/api/intentos/", datos, format="json").status_code == 201
    assert cliente.post("/api/intentos/", datos, format="json").status_code == 400
    assert Intento.objects.count() == 1


def test_save_falla_al_actualizar_o_recrear_mismo_id(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    actividad_id = crear_actividad(cliente)
    datos = payload_intento(actividad_id)
    assert cliente.post("/api/intentos/", datos, format="json").status_code == 201

    existente = Intento.objects.get(pk=datos["id"])
    existente.resultado = 4
    with pytest.raises(ValidationError):
        existente.save()

    duplicado = Intento(
        id=existente.id,
        usuario=usuario_uno,
        actividad_id=actividad_id,
        momento=existente.momento,
        respuesta="otra",
        resultado=2,
        tiempo_ms=100,
        nivel_ayuda=0,
        sesion=uuid.uuid4(),
    )
    with pytest.raises(ValidationError):
        duplicado.save()


def test_api_no_permite_put_patch_delete_405(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    actividad_id = crear_actividad(cliente)
    datos = payload_intento(actividad_id)
    assert cliente.post("/api/intentos/", datos, format="json").status_code == 201

    for url in ("/api/intentos/", f"/api/intentos/{datos['id']}/"):
        assert cliente.put(url, datos, format="json").status_code == 405
        assert cliente.patch(url, {"resultado": 4}, format="json").status_code == 405
        assert cliente.delete(url).status_code == 405


def test_rechaza_momento_mas_de_5_minutos_en_el_futuro(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    actividad_id = crear_actividad(cliente)
    ahora = timezone.now()

    futuro_invalido = payload_intento(
        actividad_id,
        momento=(ahora + timedelta(minutes=6)).isoformat(),
    )
    assert cliente.post("/api/intentos/", futuro_invalido, format="json").status_code == 400

    futuro_valido = payload_intento(
        actividad_id,
        momento=(ahora + timedelta(minutes=4)).isoformat(),
    )
    assert cliente.post("/api/intentos/", futuro_valido, format="json").status_code == 201


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("resultado", 0),
        ("resultado", 5),
        ("confianza_previa", 0),
        ("confianza_previa", 6),
        ("tiempo_ms", -1),
        ("nivel_ayuda", 4),
        ("tipo_error", "invalido"),
    ],
)
def test_validaciones_rangos_y_campos(usuario_uno, campo, valor):
    cliente = cliente_autenticado(usuario_uno)
    actividad_id = crear_actividad(cliente)
    datos = payload_intento(actividad_id, **{campo: valor})
    assert cliente.post("/api/intentos/", datos, format="json").status_code == 400
    assert Intento.objects.count() == 0


def test_campos_opcionales_nulos(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    actividad_id = crear_actividad(cliente)
    datos = payload_intento(actividad_id, confianza_previa=None, tipo_error=None)
    resp = cliente.post("/api/intentos/", datos, format="json")
    assert resp.status_code == 201


def test_rechaza_actividad_de_otro_usuario(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    cliente_dos = cliente_autenticado(usuario_dos)
    actividad_dos = crear_actividad(cliente_dos)

    datos = payload_intento(actividad_dos)
    assert cliente_uno.post("/api/intentos/", datos, format="json").status_code == 400
    assert Intento.objects.count() == 0


def test_aislamiento_entre_usuarios(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    cliente_dos = cliente_autenticado(usuario_dos)
    actividad_uno = crear_actividad(cliente_uno)
    datos = payload_intento(actividad_uno)
    assert cliente_uno.post("/api/intentos/", datos, format="json").status_code == 201

    assert cliente_dos.get("/api/intentos/").json()["results"] == []
    assert cliente_dos.get(f"/api/intentos/{datos['id']}/").status_code == 404


def test_sin_sesion_responde_403():
    assert APIClient().get("/api/intentos/").status_code == 403
