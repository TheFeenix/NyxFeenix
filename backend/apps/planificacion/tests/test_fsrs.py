import json
from datetime import datetime, timedelta, timezone

import pytest

from apps.planificacion.registro import crear_planificador


def test_fsrs_ida_y_vuelta_json():
    planificador = crear_planificador("fsrs", 0.90)
    assert planificador.nombre == "fsrs"

    momento = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    inicial = planificador.estado_inicial(momento)
    assert json.loads(json.dumps(inicial)) == inicial

    revisado = planificador.revisar(inicial, 4, momento)
    copia = json.loads(json.dumps(revisado))
    assert copia == revisado
    assert planificador.proximo_repaso(copia) == planificador.proximo_repaso(revisado)


def test_fsrs_determinista_para_mismo_historial():
    planificador = crear_planificador("fsrs", 0.90)
    inicio = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    historial = [(inicio, 4), (inicio + timedelta(days=10), 3), (inicio + timedelta(days=25), 3)]

    estado_uno = planificador.estado_inicial(inicio)
    estado_dos = planificador.estado_inicial(inicio)
    for momento, resultado in historial:
        estado_uno = planificador.revisar(estado_uno, resultado, momento)
        estado_dos = planificador.revisar(estado_dos, resultado, momento)

    assert estado_uno == estado_dos
    assert planificador.proximo_repaso(estado_uno) == planificador.proximo_repaso(estado_dos)


def test_fsrs_orden_de_proximos_repasos_desde_estado_inicial():
    planificador = crear_planificador("fsrs", 0.90)
    momento = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    inicial = planificador.estado_inicial(momento)

    proximos = [
        planificador.proximo_repaso(planificador.revisar(inicial, resultado, momento))
        for resultado in (1, 2, 3, 4)
    ]
    assert proximos[0] <= proximos[1] <= proximos[2] <= proximos[3]


def test_fsrs_orden_de_proximos_repasos_desde_estado_review():
    planificador = crear_planificador("fsrs", 0.90)
    inicio = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    estado = planificador.revisar(planificador.estado_inicial(inicio), 4, inicio)
    momento = inicio + timedelta(days=10)

    proximos = [
        planificador.proximo_repaso(planificador.revisar(estado, resultado, momento))
        for resultado in (1, 2, 3, 4)
    ]
    assert proximos[0] <= proximos[1] <= proximos[2] <= proximos[3]


def test_fsrs_rechaza_resultado_invalido_y_convierte_zona_horaria():
    planificador = crear_planificador("fsrs", 0.90)
    zona = timezone(timedelta(hours=-6))
    momento_local = datetime(2026, 1, 1, 12, 0, tzinfo=zona)
    estado = planificador.estado_inicial(momento_local)
    revisado = planificador.revisar(estado, 3, momento_local)
    assert planificador.proximo_repaso(revisado).utcoffset() == timedelta(0)

    with pytest.raises(ValueError):
        planificador.revisar(estado, 0, momento_local)


def test_registro_rechaza_planificador_desconocido():
    with pytest.raises(ValueError):
        crear_planificador("inexistente", 0.90)
