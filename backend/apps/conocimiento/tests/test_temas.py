from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.conocimiento.models import Tema
from apps.conocimiento.servicios import TemaDTO, listar_temas, obtener_tema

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


def test_crear_tema_con_valores_por_defecto(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    respuesta = cliente.post("/api/temas/", {"nombre": "Calculo"}, format="json")
    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["nombre"] == "Calculo"
    assert datos["objetivo"] == ""
    assert datos["fecha_objetivo"] is None
    assert datos["retencion_deseada"] == "0.90"
    assert datos["archivado"] is False


def test_crear_tema_con_fecha_objetivo_hoy_o_futura(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    hoy = timezone.localdate()
    resp_hoy = cliente.post(
        "/api/temas/",
        {"nombre": "Algebra", "fecha_objetivo": hoy.isoformat()},
        format="json",
    )
    resp_futura = cliente.post(
        "/api/temas/",
        {"nombre": "Fisica", "fecha_objetivo": (hoy + timedelta(days=30)).isoformat()},
        format="json",
    )
    assert resp_hoy.status_code == 201
    assert resp_futura.status_code == 201


def test_rechaza_fecha_objetivo_pasada(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    ayer = timezone.localdate() - timedelta(days=1)
    respuesta = cliente.post(
        "/api/temas/",
        {"nombre": "Historia", "fecha_objetivo": ayer.isoformat()},
        format="json",
    )
    assert respuesta.status_code == 400
    assert Tema.objects.count() == 0


@pytest.mark.parametrize("valor", ["0.69", "0.00", "1.00", "1.50"])
def test_rechaza_retencion_fuera_de_rango(usuario_uno, valor):
    cliente = cliente_autenticado(usuario_uno)
    respuesta = cliente.post(
        "/api/temas/",
        {"nombre": "Quimica", "retencion_deseada": valor},
        format="json",
    )
    assert respuesta.status_code == 400
    assert Tema.objects.count() == 0


@pytest.mark.parametrize("valor", ["0.70", "0.99"])
def test_acepta_retencion_en_limites(usuario_uno, valor):
    cliente = cliente_autenticado(usuario_uno)
    respuesta = cliente.post(
        "/api/temas/",
        {"nombre": f"Tema {valor}", "retencion_deseada": valor},
        format="json",
    )
    assert respuesta.status_code == 201
    assert respuesta.json()["retencion_deseada"] == valor


def test_delete_archiva_sin_borrar(usuario_uno):
    tema = Tema.objects.create(usuario=usuario_uno, nombre="Redes")
    cliente = cliente_autenticado(usuario_uno)
    respuesta = cliente.delete(f"/api/temas/{tema.pk}/")
    assert respuesta.status_code == 204
    tema.refresh_from_db()
    assert tema.archivado is True


def test_patch_archivar_y_desarchivar(usuario_uno):
    tema = Tema.objects.create(usuario=usuario_uno, nombre="Sistemas")
    cliente = cliente_autenticado(usuario_uno)

    resp_archivar = cliente.patch(
        f"/api/temas/{tema.pk}/",
        {"archivado": True},
        format="json",
    )
    assert resp_archivar.status_code == 200
    assert resp_archivar.json()["archivado"] is True

    resp_desarchivar = cliente.patch(
        f"/api/temas/{tema.pk}/",
        {"archivado": False},
        format="json",
    )
    assert resp_desarchivar.status_code == 200
    assert resp_desarchivar.json()["archivado"] is False


def test_patch_no_falla_con_fecha_pasada_ya_guardada(usuario_uno):
    ayer = timezone.localdate() - timedelta(days=1)
    tema = Tema.objects.create(usuario=usuario_uno, nombre="Logica", fecha_objetivo=ayer)
    cliente = cliente_autenticado(usuario_uno)
    respuesta = cliente.patch(
        f"/api/temas/{tema.pk}/",
        {"archivado": True},
        format="json",
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["fecha_objetivo"] == ayer.isoformat()
    assert respuesta.json()["archivado"] is True


def test_sin_sesion_responde_403():
    cliente = APIClient()
    assert cliente.get("/api/temas/").status_code == 403
    assert cliente.post("/api/temas/", {"nombre": "Anonimo"}, format="json").status_code == 403


def test_aislamiento_entre_usuarios(usuario_uno, usuario_dos):
    tema = Tema.objects.create(usuario=usuario_uno, nombre="Privado")
    cliente_dos = cliente_autenticado(usuario_dos)

    lista = cliente_dos.get("/api/temas/")
    assert lista.status_code == 200
    assert lista.json()["results"] == []

    assert cliente_dos.get(f"/api/temas/{tema.pk}/").status_code == 404
    assert (
        cliente_dos.patch(f"/api/temas/{tema.pk}/", {"nombre": "Robado"}, format="json").status_code
        == 404
    )
    assert (
        cliente_dos.put(f"/api/temas/{tema.pk}/", {"nombre": "Robado"}, format="json").status_code
        == 404
    )
    assert cliente_dos.delete(f"/api/temas/{tema.pk}/").status_code == 404

    tema.refresh_from_db()
    assert tema.nombre == "Privado"
    assert tema.archivado is False


def test_usuario_no_puede_suplantar_propietario(usuario_uno, usuario_dos):
    cliente = cliente_autenticado(usuario_uno)
    respuesta = cliente.post(
        "/api/temas/",
        {"nombre": "Mio", "usuario": usuario_dos.pk},
        format="json",
    )
    assert respuesta.status_code == 201
    tema = Tema.objects.get(pk=respuesta.json()["id"])
    assert tema.usuario_id == usuario_uno.pk


def test_servicios_publicos_devuelven_dataclass(usuario_uno, usuario_dos):
    tema_uno = Tema.objects.create(
        usuario=usuario_uno,
        nombre="Calculo",
        objetivo="Derivadas",
        retencion_deseada=Decimal("0.85"),
    )
    Tema.objects.create(usuario=usuario_dos, nombre="Otro")

    lista = listar_temas(usuario_uno)
    assert len(lista) == 1
    assert isinstance(lista[0], TemaDTO)
    assert not isinstance(lista[0], Tema)
    assert lista[0].id == tema_uno.pk
    assert lista[0].retencion_deseada == Decimal("0.85")

    obtenido = obtener_tema(usuario_uno, tema_uno.pk)
    assert isinstance(obtenido, TemaDTO)
    assert not isinstance(obtenido, Tema)
    assert obtenido.nombre == "Calculo"

    assert obtener_tema(usuario_dos, tema_uno.pk) is None
    assert obtener_tema(usuario_uno, 999999) is None
