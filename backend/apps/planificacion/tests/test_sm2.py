import ast
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from apps.planificacion.registro import crear_planificador
from apps.planificacion.sm2 import PlanificadorSM2


def test_secuencia_de_referencia_sm2():
    planificador = crear_planificador("sm2", 0.95)
    assert planificador.nombre == "sm2"

    momento = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    estado = planificador.estado_inicial(momento)
    assert estado["repeticiones"] == 0
    assert estado["intervalo"] == 0
    assert estado["ef"] == pytest.approx(2.5)

    resultados = [3, 3, 3, 4, 1, 3]
    intervalos_esperados = [1, 6, 15, 38, 1, 1]
    ef_esperados = [2.5, 2.5, 2.5, 2.6, 2.6, 2.6]

    intervalos = []
    efs = []
    for resultado, intervalo_esperado in zip(resultados, intervalos_esperados):
        estado = planificador.revisar(estado, resultado, momento)
        intervalos.append(estado["intervalo"])
        efs.append(estado["ef"])
        assert planificador.proximo_repaso(estado) == momento + timedelta(days=intervalo_esperado)
        momento = planificador.proximo_repaso(estado)

    assert intervalos == intervalos_esperados
    for obtenido, esperado in zip(efs, ef_esperados):
        assert obtenido == pytest.approx(esperado)


def test_dificil_desde_estado_inicial():
    planificador = PlanificadorSM2()
    momento = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    estado = planificador.estado_inicial(momento)
    estado = planificador.revisar(estado, 2, momento)
    assert estado["intervalo"] == 1
    assert estado["ef"] == pytest.approx(2.36)
    assert planificador.proximo_repaso(estado) == momento + timedelta(days=1)


def test_sm2_es_serializable_en_json_y_rechaza_resultado_invalido():
    planificador = PlanificadorSM2()
    momento = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    estado = planificador.estado_inicial(momento)
    assert json.loads(json.dumps(estado)) == estado
    with pytest.raises(ValueError):
        planificador.revisar(estado, 5, momento)


def test_sm2_no_importa_django():
    ruta = Path(__file__).resolve().parents[1] / "sm2.py"
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                assert not alias.name.startswith("django")
        if isinstance(nodo, ast.ImportFrom) and nodo.module:
            assert not nodo.module.startswith("django")
