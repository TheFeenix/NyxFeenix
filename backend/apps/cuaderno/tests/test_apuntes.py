import logging
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.cuaderno.models import Apunte, VersionApunte
from apps.cuaderno.servicios import ApunteDTO, listar_apuntes, obtener_apunte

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


def test_crear_apunte_crea_version_uno(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    respuesta = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Limites", "contenido": "Definicion inicial"},
        format="json",
    )
    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["version"] == 1
    assert datos["tema"] == tema_id
    versiones = VersionApunte.objects.filter(apunte_id=datos["id"])
    assert versiones.count() == 1
    assert versiones.first().version == 1
    assert versiones.first().contenido == "Definicion inicial"


def test_actualizar_incrementa_version_y_guarda_historial(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    creado = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Derivadas", "contenido": "v1"},
        format="json",
    ).json()

    actualizado = cliente.patch(
        f"/api/apuntes/{creado['id']}/",
        {"version_base": 1, "contenido": "v2"},
        format="json",
    )
    assert actualizado.status_code == 200
    assert actualizado.json()["version"] == 2
    assert actualizado.json()["contenido"] == "v2"

    versiones = cliente.get(f"/api/apuntes/{creado['id']}/versiones/")
    assert versiones.status_code == 200
    items = versiones.json()["results"]
    assert [(v["version"], v["contenido"]) for v in items] == [(1, "v1"), (2, "v2")]


def test_actualizacion_exige_version_base(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    creado = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Integrales", "contenido": "v1"},
        format="json",
    ).json()

    respuesta = cliente.patch(
        f"/api/apuntes/{creado['id']}/",
        {"contenido": "sin base"},
        format="json",
    )
    assert respuesta.status_code == 400
    assert Apunte.objects.get(pk=creado["id"]).version == 1


def test_conflicto_de_version_y_una_sola_escritura(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    creado = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Series", "contenido": "original"},
        format="json",
    ).json()

    primera = cliente.patch(
        f"/api/apuntes/{creado['id']}/",
        {"version_base": 1, "contenido": "cambio uno"},
        format="json",
    )
    segunda = cliente.patch(
        f"/api/apuntes/{creado['id']}/",
        {"version_base": 1, "contenido": "cambio dos"},
        format="json",
    )
    assert primera.status_code == 200
    assert segunda.status_code == 409
    cuerpo = segunda.json()
    assert cuerpo["codigo"] == "conflicto_de_version"
    assert "detalle" in cuerpo
    assert cuerpo["actual"]["version"] == 2
    assert cuerpo["actual"]["contenido"] == "cambio uno"

    apunte = Apunte.objects.get(pk=creado["id"])
    assert apunte.version == 2
    assert apunte.contenido == "cambio uno"
    assert VersionApunte.objects.filter(apunte=apunte).count() == 2


def test_put_con_conflicto_responde_409(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    creado = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Vectores", "contenido": "v1"},
        format="json",
    ).json()
    cliente.patch(
        f"/api/apuntes/{creado['id']}/",
        {"version_base": 1, "contenido": "v2"},
        format="json",
    )
    respuesta = cliente.put(
        f"/api/apuntes/{creado['id']}/",
        {"version_base": 1, "tema": tema_id, "titulo": "Vectores", "contenido": "v3"},
        format="json",
    )
    assert respuesta.status_code == 409
    assert respuesta.json()["codigo"] == "conflicto_de_version"


def test_rechaza_tema_de_otro_usuario_o_inexistente(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    cliente_dos = cliente_autenticado(usuario_dos)
    tema_dos = crear_tema(cliente_dos, "Ajeno")

    resp_ajeno = cliente_uno.post(
        "/api/apuntes/",
        {"tema": tema_dos, "titulo": "Intento", "contenido": "x"},
        format="json",
    )
    resp_inexistente = cliente_uno.post(
        "/api/apuntes/",
        {"tema": 999999, "titulo": "Intento", "contenido": "x"},
        format="json",
    )
    assert resp_ajeno.status_code == 400
    assert resp_inexistente.status_code == 400
    assert Apunte.objects.count() == 0


def test_filtro_tema(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    cliente_dos = cliente_autenticado(usuario_dos)
    tema_a = crear_tema(cliente_uno, "A")
    tema_b = crear_tema(cliente_uno, "B")
    tema_otro = crear_tema(cliente_dos, "Otro")

    apunte_a = cliente_uno.post(
        "/api/apuntes/",
        {"tema": tema_a, "titulo": "Nota A", "contenido": ""},
        format="json",
    ).json()
    cliente_uno.post(
        "/api/apuntes/",
        {"tema": tema_b, "titulo": "Nota B", "contenido": ""},
        format="json",
    )

    resp_a = cliente_uno.get("/api/apuntes/", {"tema": tema_a})
    assert resp_a.status_code == 200
    assert [item["id"] for item in resp_a.json()["results"]] == [apunte_a["id"]]

    resp_otro = cliente_uno.get("/api/apuntes/", {"tema": tema_otro})
    assert resp_otro.status_code == 200
    assert resp_otro.json()["results"] == []

    assert cliente_uno.get("/api/apuntes/", {"tema": "abc"}).status_code == 400


def test_filtro_modificado_desde(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    viejo = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Viejo", "contenido": ""},
        format="json",
    ).json()
    nuevo = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Nuevo", "contenido": ""},
        format="json",
    ).json()

    ahora = timezone.now()
    Apunte.objects.filter(pk=viejo["id"]).update(modificado=ahora - timedelta(hours=2))
    Apunte.objects.filter(pk=nuevo["id"]).update(modificado=ahora)
    corte = ahora - timedelta(hours=1)

    respuesta = cliente.get("/api/apuntes/", {"modificado_desde": corte.isoformat()})
    assert respuesta.status_code == 200
    assert [item["id"] for item in respuesta.json()["results"]] == [nuevo["id"]]

    assert cliente.get("/api/apuntes/", {"modificado_desde": "no-es-fecha"}).status_code == 400


def test_versiones_son_solo_lectura(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    creado = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Solo lectura", "contenido": "v1"},
        format="json",
    ).json()

    url = f"/api/apuntes/{creado['id']}/versiones/"
    assert cliente.post(url, {"contenido": "hack"}, format="json").status_code == 405
    assert cliente.delete(url).status_code == 405


def test_aislamiento_entre_usuarios(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    cliente_dos = cliente_autenticado(usuario_dos)
    tema_uno = crear_tema(cliente_uno)
    creado = cliente_uno.post(
        "/api/apuntes/",
        {"tema": tema_uno, "titulo": "Privado", "contenido": "secreto"},
        format="json",
    ).json()

    assert cliente_dos.get("/api/apuntes/").json()["results"] == []
    assert cliente_dos.get(f"/api/apuntes/{creado['id']}/").status_code == 404
    assert (
        cliente_dos.patch(
            f"/api/apuntes/{creado['id']}/",
            {"version_base": 1, "contenido": "robado"},
            format="json",
        ).status_code
        == 404
    )
    assert cliente_dos.delete(f"/api/apuntes/{creado['id']}/").status_code == 404
    assert cliente_dos.get(f"/api/apuntes/{creado['id']}/versiones/").status_code == 404


def test_sin_sesion_responde_403():
    cliente = APIClient()
    assert cliente.get("/api/apuntes/").status_code == 403


def test_contenido_no_aparece_en_logs(usuario_uno, caplog):
    caplog.set_level(logging.DEBUG, logger="apps")
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    marcador = "SECRETO-CONTENIDO-12345"
    creado = cliente.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Diario", "contenido": marcador},
        format="json",
    ).json()
    cliente.patch(
        f"/api/apuntes/{creado['id']}/",
        {"version_base": 1, "contenido": f"{marcador}-actualizado"},
        format="json",
    )
    assert marcador not in caplog.text


def test_servicios_publicos_devuelven_dataclass(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente_uno)
    creado = cliente_uno.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Resumen", "contenido": "hola"},
        format="json",
    ).json()

    lista = listar_apuntes(usuario_uno, tema_id=tema_id)
    assert len(lista) == 1
    assert isinstance(lista[0], ApunteDTO)
    assert not isinstance(lista[0], Apunte)
    assert lista[0].id == creado["id"]

    obtenido = obtener_apunte(usuario_uno, creado["id"])
    assert isinstance(obtenido, ApunteDTO)
    assert obtener_apunte(usuario_dos, creado["id"]) is None
    assert listar_apuntes(usuario_uno, tema_id=999999) == []
