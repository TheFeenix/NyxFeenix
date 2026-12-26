import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.practica.models import Actividad
from apps.practica.servicios import (
    ActividadDTO,
    listar_actividades,
    obtener_actividad,
)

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


def crear_tema(cliente, nombre="Calculo"):
    respuesta = cliente.post("/api/temas/", {"nombre": nombre}, format="json")
    assert respuesta.status_code == 201
    return respuesta.json()["id"]


def crear_apunte(cliente, tema_id, titulo="Nota"):
    respuesta = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": titulo, "contenido": "Contenido"},
        format="json",
    )
    assert respuesta.status_code == 201
    return respuesta.json()["id"]


def test_crear_actividad_valores_por_defecto(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    respuesta = cliente.post(
        "/api/actividades/",
        {
            "tema": tema_id,
            "tipo": "pregunta_respuesta",
            "enunciado": "Que es un limite?",
            "respuesta_esperada": "El valor al que se aproxima una funcion.",
        },
        format="json",
    )
    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["estado"] == "aprobada"
    assert datos["criterios"] == ""
    assert datos["apunte_origen"] is None


def test_crear_actividad_con_apunte_del_mismo_tema(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    apunte_id = crear_apunte(cliente, tema_id)
    respuesta = cliente.post(
        "/api/actividades/",
        {
            "tema": tema_id,
            "tipo": "completar",
            "enunciado": "La derivada de x^2 es ___.",
            "respuesta_esperada": "2x",
            "apunte_origen": apunte_id,
        },
        format="json",
    )
    assert respuesta.status_code == 201
    assert respuesta.json()["apunte_origen"] == apunte_id


def test_rechaza_apunte_de_otro_tema(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_a = crear_tema(cliente, "A")
    tema_b = crear_tema(cliente, "B")
    apunte_b = crear_apunte(cliente, tema_b)
    respuesta = cliente.post(
        "/api/actividades/",
        {
            "tema": tema_a,
            "tipo": "respuesta_libre",
            "enunciado": "Explica A",
            "respuesta_esperada": "Respuesta",
            "apunte_origen": apunte_b,
        },
        format="json",
    )
    assert respuesta.status_code == 400
    assert Actividad.objects.count() == 0


def test_rechaza_tema_y_apunte_de_otro_usuario(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    cliente_dos = cliente_autenticado(usuario_dos)
    tema_uno = crear_tema(cliente_uno)
    tema_dos = crear_tema(cliente_dos)
    apunte_dos = crear_apunte(cliente_dos, tema_dos)

    resp_tema = cliente_uno.post(
        "/api/actividades/",
        {
            "tema": tema_dos,
            "tipo": "pregunta_respuesta",
            "enunciado": "Q",
            "respuesta_esperada": "A",
        },
        format="json",
    )
    resp_apunte = cliente_uno.post(
        "/api/actividades/",
        {
            "tema": tema_uno,
            "tipo": "pregunta_respuesta",
            "enunciado": "Q",
            "respuesta_esperada": "A",
            "apunte_origen": apunte_dos,
        },
        format="json",
    )
    assert resp_tema.status_code == 400
    assert resp_apunte.status_code == 400


def test_patch_cambiar_tema_invalida_apunte_de_otro_tema(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_a = crear_tema(cliente, "A")
    tema_b = crear_tema(cliente, "B")
    apunte_a = crear_apunte(cliente, tema_a)
    actividad = cliente.post(
        "/api/actividades/",
        {
            "tema": tema_a,
            "tipo": "pregunta_respuesta",
            "enunciado": "Q",
            "respuesta_esperada": "A",
            "apunte_origen": apunte_a,
        },
        format="json",
    ).json()

    resp_fail = cliente.patch(
        f"/api/actividades/{actividad['id']}/",
        {"tema": tema_b},
        format="json",
    )
    assert resp_fail.status_code == 400

    resp_ok = cliente.patch(
        f"/api/actividades/{actividad['id']}/",
        {"tema": tema_b, "apunte_origen": None},
        format="json",
    )
    assert resp_ok.status_code == 200
    assert resp_ok.json()["tema"] == tema_b
    assert resp_ok.json()["apunte_origen"] is None


def test_delete_archiva_sin_borrar_y_patch_estado(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    actividad = cliente.post(
        "/api/actividades/",
        {
            "tema": tema_id,
            "tipo": "pregunta_respuesta",
            "enunciado": "Q",
            "respuesta_esperada": "A",
        },
        format="json",
    ).json()

    resp_del = cliente.delete(f"/api/actividades/{actividad['id']}/")
    assert resp_del.status_code == 204
    obj = Actividad.objects.get(pk=actividad["id"])
    assert obj.estado == "archivada"

    resp_patch = cliente.patch(
        f"/api/actividades/{actividad['id']}/",
        {"estado": "aprobada"},
        format="json",
    )
    assert resp_patch.status_code == 200
    assert resp_patch.json()["estado"] == "aprobada"


def test_aislamiento_entre_usuarios(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    cliente_dos = cliente_autenticado(usuario_dos)
    tema_uno = crear_tema(cliente_uno)
    actividad = cliente_uno.post(
        "/api/actividades/",
        {
            "tema": tema_uno,
            "tipo": "pregunta_respuesta",
            "enunciado": "Privada",
            "respuesta_esperada": "R",
        },
        format="json",
    ).json()

    assert cliente_dos.get("/api/actividades/").json()["results"] == []
    assert cliente_dos.get(f"/api/actividades/{actividad['id']}/").status_code == 404
    assert (
        cliente_dos.patch(
            f"/api/actividades/{actividad['id']}/",
            {"enunciado": "Robada"},
            format="json",
        ).status_code
        == 404
    )
    assert cliente_dos.delete(f"/api/actividades/{actividad['id']}/").status_code == 404


def test_sin_sesion_responde_403():
    assert APIClient().get("/api/actividades/").status_code == 403


def test_servicios_publicos_devuelven_dataclass(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente_uno)
    actividad = cliente_uno.post(
        "/api/actividades/",
        {
            "tema": tema_id,
            "tipo": "pregunta_respuesta",
            "enunciado": "Q",
            "respuesta_esperada": "A",
        },
        format="json",
    ).json()

    lista = listar_actividades(usuario_uno, tema_id=tema_id)
    assert len(lista) == 1
    assert isinstance(lista[0], ActividadDTO)
    assert not isinstance(lista[0], Actividad)
    assert obtener_actividad(usuario_uno, actividad["id"]).id == actividad["id"]
    assert obtener_actividad(usuario_dos, actividad["id"]) is None
