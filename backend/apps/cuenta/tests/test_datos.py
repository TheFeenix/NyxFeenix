import uuid

import pytest
from django.apps import apps
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.conocimiento.models import Tema
from apps.cuaderno.models import Apunte, VersionApunte
from apps.planificacion.models import EstadoDeRepaso
from apps.practica.models import Actividad, Intento

pytestmark = pytest.mark.django_db

CLAVE_EXPORTACION = {
    Tema: "temas",
    Apunte: "apuntes",
    Actividad: "actividades",
    Intento: "intentos",
    EstadoDeRepaso: "estados_repaso",
}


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


def poblar_datos(usuario, sufijo):
    tema = Tema.objects.create(usuario=usuario, nombre=f"Tema {sufijo}")
    apunte = Apunte.objects.create(usuario=usuario, tema=tema, titulo=f"Nota {sufijo}")
    version = VersionApunte.objects.create(apunte=apunte, version=1, contenido=f"C {sufijo}")
    actividad = Actividad.objects.create(
        usuario=usuario,
        tema=tema,
        tipo="pregunta_respuesta",
        enunciado=f"Q {sufijo}",
        respuesta_esperada=f"A {sufijo}",
        apunte_origen=apunte,
    )
    intento = Intento.objects.create(
        id=uuid.uuid4(),
        usuario=usuario,
        actividad=actividad,
        momento=timezone.now(),
        respuesta=f"R {sufijo}",
        resultado=3,
        tiempo_ms=1000,
        nivel_ayuda=0,
        sesion=uuid.uuid4(),
    )
    estado = EstadoDeRepaso.objects.create(
        usuario=usuario,
        actividad=actividad,
        algoritmo="fsrs",
        estado={"ok": True},
        proximo_repaso=timezone.now(),
    )
    return {
        Tema: str(tema.pk),
        Apunte: str(apunte.pk),
        VersionApunte: str(version.pk),
        Actividad: str(actividad.pk),
        Intento: str(intento.pk),
        EstadoDeRepaso: str(estado.pk),
    }


def _modelos_con_campo_usuario():
    resultado = []
    for modelo in apps.get_models():
        if not modelo._meta.app_config.name.startswith("apps."):
            continue
        campos = {campo.name for campo in modelo._meta.get_fields()}
        if "usuario" in campos:
            resultado.append(modelo)
    return resultado


def test_exportar_y_borrar_cubren_todos_los_modelos_con_usuario(usuario_uno, usuario_dos):
    modelos_usuario = _modelos_con_campo_usuario()
    assert set(modelos_usuario) == set(CLAVE_EXPORTACION.keys())

    ids_uno = poblar_datos(usuario_uno, "uno")
    poblar_datos(usuario_dos, "dos")
    cliente = cliente_autenticado(usuario_uno)

    exportado = cliente.get("/api/cuenta/exportar/")
    assert exportado.status_code == 200
    datos = exportado.json()

    for modelo in modelos_usuario:
        clave = CLAVE_EXPORTACION[modelo]
        assert ids_uno[modelo] in [str(item["id"]) for item in datos[clave]]
    assert ids_uno[VersionApunte] in [str(item["id"]) for item in datos["versiones"]]

    resp_invalida = cliente.post(
        "/api/cuenta/borrar-datos/",
        {"confirmacion": "borrar todo"},
        format="json",
    )
    assert resp_invalida.status_code == 400
    for modelo in modelos_usuario:
        assert modelo.objects.filter(usuario=usuario_uno).count() == 1

    resp_ok = cliente.post(
        "/api/cuenta/borrar-datos/",
        {"confirmacion": "BORRAR TODO"},
        format="json",
    )
    assert resp_ok.status_code == 200

    for modelo in modelos_usuario:
        assert modelo.objects.filter(usuario=usuario_uno).count() == 0
        assert modelo.objects.filter(usuario=usuario_dos).count() == 1
    assert VersionApunte.objects.filter(apunte__usuario=usuario_uno).count() == 0
    assert VersionApunte.objects.filter(apunte__usuario=usuario_dos).count() == 1
    assert get_user_model().objects.filter(pk=usuario_uno.pk).exists()


def test_exportar_y_borrar_sin_sesion_responden_403():
    cliente = APIClient()
    assert cliente.get("/api/cuenta/exportar/").status_code == 403
    assert (
        cliente.post("/api/cuenta/borrar-datos/", {"confirmacion": "BORRAR TODO"}, format="json")
        .status_code
        == 403
    )
