import uuid
from datetime import timedelta, timezone
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone as dj_timezone
from rest_framework.test import APIClient

from apps.planificacion.models import EstadoDeRepaso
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


def crear_tema(cliente, nombre="Calculo"):
    resp = cliente.post("/api/temas/", {"nombre": nombre}, format="json")
    assert resp.status_code == 201
    return resp.json()["id"]


def crear_actividad(cliente, tema_id, enunciado="Q"):
    resp = cliente.post(
        "/api/actividades/",
        {
            "tema": tema_id,
            "tipo": "pregunta_respuesta",
            "enunciado": enunciado,
            "respuesta_esperada": "A",
        },
        format="json",
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def hacer_intento(actividad_id, momento, resultado=3, **extra):
    base = {
        "id": str(uuid.uuid4()),
        "actividad": actividad_id,
        "momento": momento.isoformat(),
        "respuesta": "A",
        "resultado": resultado,
        "confianza_previa": 3,
        "tiempo_ms": 1200,
        "nivel_ayuda": 0,
        "tipo_error": None,
        "sesion": str(uuid.uuid4()),
    }
    base.update(extra)
    return base


def test_enviar_mismo_lote_dos_veces_da_duplicados_y_mismo_estado(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    act_id = crear_actividad(cliente, tema_id)
    ahora = dj_timezone.now()
    intento = hacer_intento(act_id, ahora - timedelta(hours=2), resultado=4)

    primera = cliente.post("/api/intentos/lote/", {"intentos": [intento]}, format="json")
    assert primera.status_code == 200
    assert primera.json() == {
        "aceptados": [intento["id"]],
        "duplicados": [],
        "rechazados": [],
    }
    estado_uno = EstadoDeRepaso.objects.get(usuario=usuario_uno, actividad_id=act_id)

    intento_otra_zona = dict(intento)
    momento_local = (ahora - timedelta(hours=2)).astimezone(timezone(timedelta(hours=-6)))
    intento_otra_zona["momento"] = momento_local.isoformat()
    segunda = cliente.post("/api/intentos/lote/", {"intentos": [intento_otra_zona]}, format="json")
    assert segunda.status_code == 200
    assert segunda.json() == {
        "aceptados": [],
        "duplicados": [intento["id"]],
        "rechazados": [],
    }
    estado_dos = EstadoDeRepaso.objects.get(usuario=usuario_uno, actividad_id=act_id)
    assert estado_dos.estado == estado_uno.estado
    assert estado_dos.proximo_repaso == estado_uno.proximo_repaso


def test_permutar_y_repartir_lotes_da_mismo_estado(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    act_a = crear_actividad(cliente, tema_id, "A")
    act_b = crear_actividad(cliente, tema_id, "B")
    act_c = crear_actividad(cliente, tema_id, "C")

    t1 = dj_timezone.now() - timedelta(days=10)
    t2 = t1 + timedelta(days=3)
    t3 = t2 + timedelta(days=4)

    def generar_para(act_id, ids):
        return [
            hacer_intento(act_id, t1, 4, id=ids[0]),
            hacer_intento(act_id, t2, 3, id=ids[1]),
            hacer_intento(act_id, t3, 2, id=ids[2]),
        ]

    ids = [str(uuid.UUID(int=i)) for i in (1, 2, 3)]
    lote_a = generar_para(act_a, ids)
    lote_b = list(reversed(generar_para(act_b, [str(uuid.UUID(int=i)) for i in (4, 5, 6)])))
    lote_c = generar_para(act_c, [str(uuid.UUID(int=i)) for i in (7, 8, 9)])

    resp_a = cliente.post("/api/intentos/lote/", {"intentos": lote_a}, format="json")
    resp_b = cliente.post("/api/intentos/lote/", {"intentos": lote_b}, format="json")
    assert resp_a.status_code == 200
    assert resp_b.status_code == 200
    for intento in lote_c:
        resp = cliente.post("/api/intentos/lote/", {"intentos": [intento]}, format="json")
        assert resp.status_code == 200

    ea = EstadoDeRepaso.objects.get(usuario=usuario_uno, actividad_id=act_a)
    eb = EstadoDeRepaso.objects.get(usuario=usuario_uno, actividad_id=act_b)
    ec = EstadoDeRepaso.objects.get(usuario=usuario_uno, actividad_id=act_c)
    assert ea.estado == eb.estado == ec.estado
    assert ea.proximo_repaso == eb.proximo_repaso == ec.proximo_repaso


def test_lote_con_mismo_id_y_datos_distintos_rechaza(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    act_id = crear_actividad(cliente, tema_id)
    intento = hacer_intento(act_id, dj_timezone.now(), resultado=3)
    resp_crear = cliente.post("/api/intentos/lote/", {"intentos": [intento]}, format="json")
    assert resp_crear.status_code == 200

    modificado = dict(intento, resultado=4)
    resp = cliente.post("/api/intentos/lote/", {"intentos": [modificado]}, format="json")
    assert resp.status_code == 200
    assert resp.json()["aceptados"] == []
    assert resp.json()["duplicados"] == []
    assert len(resp.json()["rechazados"]) == 1
    assert resp.json()["rechazados"][0]["id"] == intento["id"]
    assert Intento.objects.get(pk=intento["id"]).resultado == 3


def test_lote_mixto_acepta_validos_y_rechaza_invalidos(usuario_uno, usuario_dos):
    cliente_uno = cliente_autenticado(usuario_uno)
    cliente_dos = cliente_autenticado(usuario_dos)
    tema_uno = crear_tema(cliente_uno)
    act_uno = crear_actividad(cliente_uno, tema_uno)
    tema_dos = crear_tema(cliente_dos)
    act_dos = crear_actividad(cliente_dos, tema_dos)

    valido = hacer_intento(act_uno, dj_timezone.now(), resultado=3)
    invalido_rango = hacer_intento(act_uno, dj_timezone.now(), resultado=9)
    ajeno = hacer_intento(act_dos, dj_timezone.now(), resultado=3)

    resp = cliente_uno.post(
        "/api/intentos/lote/",
        {"intentos": [valido, invalido_rango, ajeno]},
        format="json",
    )
    assert resp.status_code == 200
    cuerpo = resp.json()
    assert cuerpo["aceptados"] == [valido["id"]]
    assert cuerpo["duplicados"] == []
    assert {item["id"] for item in cuerpo["rechazados"]} == {
        invalido_rango["id"],
        ajeno["id"],
    }


def test_lote_rechaza_mas_de_200_intentos(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    resp = cliente.post(
        "/api/intentos/lote/",
        {"intentos": [{} for _ in range(201)]},
        format="json",
    )
    assert resp.status_code == 400


def test_post_intento_individual_reconstruye_estado(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    act_id = crear_actividad(cliente, tema_id)
    intento = hacer_intento(act_id, dj_timezone.now(), resultado=3)

    assert cliente.post("/api/intentos/", intento, format="json").status_code == 201
    assert EstadoDeRepaso.objects.filter(usuario=usuario_uno, actividad_id=act_id).exists()


def test_cola_incluye_vencidas_y_nuevas_y_excluye_archivadas(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_activo = crear_tema(cliente, "Activo")
    tema_archivado = crear_tema(cliente, "Archivado")
    cliente.delete(f"/api/temas/{tema_archivado}/")

    act_vencida = crear_actividad(cliente, tema_activo, "Vencida")
    act_futura = crear_actividad(cliente, tema_activo, "Futura")
    act_nueva_1 = crear_actividad(cliente, tema_activo, "Nueva 1")
    act_nueva_2 = crear_actividad(cliente, tema_activo, "Nueva 2")
    act_archivada = crear_actividad(cliente, tema_activo, "Archivada")
    cliente.delete(f"/api/actividades/{act_archivada}/")
    crear_actividad(cliente, tema_archivado, "De tema archivado")
    Actividad.objects.create(
        usuario=usuario_uno,
        tema_id=tema_activo,
        tipo="pregunta_respuesta",
        enunciado="Candidata",
        respuesta_esperada="A",
        estado="candidata",
    )

    ahora = dj_timezone.now()
    EstadoDeRepaso.objects.create(
        usuario=usuario_uno,
        actividad_id=act_vencida,
        algoritmo="fsrs",
        estado={"ok": True},
        proximo_repaso=ahora + timedelta(days=1),
    )
    EstadoDeRepaso.objects.create(
        usuario=usuario_uno,
        actividad_id=act_futura,
        algoritmo="fsrs",
        estado={"ok": True},
        proximo_repaso=ahora + timedelta(days=10),
    )

    resp = cliente.get("/api/cola/", {"dias": 2, "limite_nuevas": 1})
    assert resp.status_code == 200
    cuerpo = resp.json()
    assert "generada_en" in cuerpo
    resumen = [(item["actividad"]["id"], item["nueva"]) for item in cuerpo["items"]]
    assert resumen == [(act_vencida, False), (act_nueva_1, True)]
    assert act_nueva_2 not in [item["actividad"]["id"] for item in cuerpo["items"]]


def test_comando_reconstruir_estados_segunda_ejecucion_es_cero(usuario_uno):
    cliente = cliente_autenticado(usuario_uno)
    tema_id = crear_tema(cliente)
    act_id = crear_actividad(cliente, tema_id)
    intento = hacer_intento(act_id, dj_timezone.now(), resultado=3)
    assert cliente.post("/api/intentos/", intento, format="json").status_code == 201
    EstadoDeRepaso.objects.all().delete()

    salida_uno = StringIO()
    call_command("reconstruir_estados", stdout=salida_uno)
    assert "1" in salida_uno.getvalue()

    salida_dos = StringIO()
    call_command("reconstruir_estados", stdout=salida_dos)
    assert "0" in salida_dos.getvalue()


def test_lote_y_cola_sin_sesion_responden_403():
    cliente = APIClient()
    assert cliente.post("/api/intentos/lote/", {"intentos": []}, format="json").status_code == 403
    assert cliente.get("/api/cola/").status_code == 403
