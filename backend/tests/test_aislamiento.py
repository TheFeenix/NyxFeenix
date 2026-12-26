import uuid

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def crear_usuario(nombre):
    return get_user_model().objects.create_user(username=nombre, password="clave-segura-123")


def cliente_de(usuario):
    cliente = APIClient()
    cliente.force_authenticate(user=usuario)
    return cliente


def test_aislamiento_en_todos_los_endpoints():
    usuario_uno = crear_usuario("uno")
    usuario_dos = crear_usuario("dos")
    c1 = cliente_de(usuario_uno)
    c2 = cliente_de(usuario_dos)

    tema_id = c1.post("/api/temas/", {"nombre": "Tema 1"}, format="json").json()["id"]
    apunte_id = c1.post(
        "/api/apuntes/",
        {"tema": tema_id, "titulo": "Apunte 1", "contenido": "Privado"},
        format="json",
    ).json()["id"]
    actividad_id = c1.post(
        "/api/actividades/",
        {
            "tema": tema_id,
            "tipo": "pregunta_respuesta",
            "enunciado": "Pregunta 1",
            "respuesta_esperada": "Respuesta 1",
            "apunte_origen": apunte_id,
        },
        format="json",
    ).json()["id"]
    intento_id = str(uuid.uuid4())
    resp_intento = c1.post(
        "/api/intentos/",
        {
            "id": intento_id,
            "actividad": actividad_id,
            "momento": timezone.now().isoformat(),
            "respuesta": "Respuesta 1",
            "resultado": 3,
            "tiempo_ms": 900,
            "nivel_ayuda": 0,
            "sesion": str(uuid.uuid4()),
        },
        format="json",
    )
    assert resp_intento.status_code == 201

    assert c2.get("/api/temas/").json()["results"] == []
    assert c2.get(f"/api/temas/{tema_id}/").status_code == 404
    assert c2.patch(f"/api/temas/{tema_id}/", {"nombre": "X"}, format="json").status_code == 404
    assert c2.delete(f"/api/temas/{tema_id}/").status_code == 404

    assert c2.get("/api/apuntes/").json()["results"] == []
    assert c2.get(f"/api/apuntes/{apunte_id}/").status_code == 404
    assert (
        c2.patch(
            f"/api/apuntes/{apunte_id}/",
            {"version_base": 1, "contenido": "X"},
            format="json",
        ).status_code
        == 404
    )
    assert c2.delete(f"/api/apuntes/{apunte_id}/").status_code == 404
    assert c2.get(f"/api/apuntes/{apunte_id}/versiones/").status_code == 404

    assert c2.get("/api/actividades/").json()["results"] == []
    assert c2.get(f"/api/actividades/{actividad_id}/").status_code == 404
    assert (
        c2.patch(
            f"/api/actividades/{actividad_id}/",
            {"enunciado": "X"},
            format="json",
        ).status_code
        == 404
    )
    assert c2.delete(f"/api/actividades/{actividad_id}/").status_code == 404

    assert c2.get("/api/intentos/").json()["results"] == []
    assert c2.get(f"/api/intentos/{intento_id}/").status_code == 404
    assert c2.get("/api/cola/").json()["items"] == []
    assert c2.get("/api/metricas/resumen/", {"tema": tema_id}).status_code == 404

    exportado = c2.get("/api/cuenta/exportar/").json()
    for clave in ("temas", "apuntes", "versiones", "actividades", "intentos", "estados_repaso"):
        assert exportado[clave] == []
