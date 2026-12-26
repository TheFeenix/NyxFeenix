import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def limpiar_cache():
    cache.clear()


@pytest.fixture
def usuario():
    return get_user_model().objects.create_user(
        username="ana",
        password="clave-segura-123",
    )


@pytest.fixture
def cliente_csrf():
    return APIClient(enforce_csrf_checks=True)


def obtener_csrf(cliente):
    respuesta = cliente.get("/api/sesion/csrf/")
    assert respuesta.status_code == 200
    assert "csrftoken" in respuesta.cookies
    return respuesta.cookies["csrftoken"].value


def test_sesion_anonima(cliente_csrf):
    respuesta = cliente_csrf.get("/api/sesion/")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"autenticado": False, "usuario": None}


def test_login_sin_csrf_falla_403(cliente_csrf, usuario):
    obtener_csrf(cliente_csrf)
    respuesta = cliente_csrf.post(
        "/api/sesion/login/",
        {"usuario": usuario.username, "clave": "clave-segura-123"},
        format="json",
    )
    assert respuesta.status_code == 403


def test_login_correcto_y_sesion_activa(cliente_csrf, usuario):
    token = obtener_csrf(cliente_csrf)
    respuesta = cliente_csrf.post(
        "/api/sesion/login/",
        {"usuario": usuario.username, "clave": "clave-segura-123"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert respuesta.status_code == 200
    assert respuesta.json() == {"autenticado": True, "usuario": "ana"}

    sesion = cliente_csrf.get("/api/sesion/")
    assert sesion.status_code == 200
    assert sesion.json() == {"autenticado": True, "usuario": "ana"}


def test_login_acepta_origen_de_desarrollo(cliente_csrf, usuario):
    token = obtener_csrf(cliente_csrf)
    respuesta = cliente_csrf.post(
        "/api/sesion/login/",
        {"usuario": usuario.username, "clave": "clave-segura-123"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
        HTTP_ORIGIN="http://localhost:5173",
    )
    assert respuesta.status_code == 200


def test_login_incorrecto(cliente_csrf, usuario):
    token = obtener_csrf(cliente_csrf)
    respuesta = cliente_csrf.post(
        "/api/sesion/login/",
        {"usuario": usuario.username, "clave": "clave-erronea"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "credenciales_invalidas"

    sesion = cliente_csrf.get("/api/sesion/")
    assert sesion.json() == {"autenticado": False, "usuario": None}


def test_endpoint_protegido_sin_sesion_responde_403(cliente_csrf):
    token = obtener_csrf(cliente_csrf)
    respuesta = cliente_csrf.post(
        "/api/sesion/logout/",
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert respuesta.status_code == 403


def test_logout_sin_csrf_falla_403(cliente_csrf, usuario):
    token = obtener_csrf(cliente_csrf)
    login_resp = cliente_csrf.post(
        "/api/sesion/login/",
        {"usuario": usuario.username, "clave": "clave-segura-123"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert login_resp.status_code == 200

    respuesta = cliente_csrf.post("/api/sesion/logout/", format="json")
    assert respuesta.status_code == 403

    sesion = cliente_csrf.get("/api/sesion/")
    assert sesion.json() == {"autenticado": True, "usuario": "ana"}


def test_logout_cierra_sesion(cliente_csrf, usuario):
    token = obtener_csrf(cliente_csrf)
    login_resp = cliente_csrf.post(
        "/api/sesion/login/",
        {"usuario": usuario.username, "clave": "clave-segura-123"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert login_resp.status_code == 200

    token_rotado = cliente_csrf.cookies["csrftoken"].value
    respuesta = cliente_csrf.post(
        "/api/sesion/logout/",
        format="json",
        HTTP_X_CSRFTOKEN=token_rotado,
    )
    assert respuesta.status_code == 200
    assert respuesta.json() == {"autenticado": False, "usuario": None}

    sesion = cliente_csrf.get("/api/sesion/")
    assert sesion.json() == {"autenticado": False, "usuario": None}


def test_limite_de_intentos_login(cliente_csrf, usuario):
    token = obtener_csrf(cliente_csrf)
    for _ in range(10):
        respuesta = cliente_csrf.post(
            "/api/sesion/login/",
            {"usuario": usuario.username, "clave": "clave-erronea"},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        assert respuesta.status_code == 401

    respuesta = cliente_csrf.post(
        "/api/sesion/login/",
        {"usuario": usuario.username, "clave": "clave-erronea"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert respuesta.status_code == 429
