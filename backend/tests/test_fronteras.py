import ast
from pathlib import Path


def _violaciones_en_archivo(ruta: Path, app_actual: str) -> list[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    violaciones = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            for alias in nodo.names:
                partes = alias.name.split(".")
                if len(partes) >= 2 and partes[0] == "apps" and partes[1] != app_actual:
                    esperado = f"apps.{partes[1]}.servicios"
                    if alias.name != esperado:
                        violaciones.append(f"{ruta}:{nodo.lineno} import {alias.name}")
        if isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
            partes = nodo.module.split(".")
            if len(partes) >= 2 and partes[0] == "apps" and partes[1] != app_actual:
                esperado = f"apps.{partes[1]}.servicios"
                if nodo.module == esperado:
                    continue
                if nodo.module == f"apps.{partes[1]}" and all(
                    alias.name == "servicios" for alias in nodo.names
                ):
                    continue
                violaciones.append(f"{ruta}:{nodo.lineno} from {nodo.module} import ...")
    return violaciones


def test_fronteras_entre_apps_solo_por_servicios():
    raiz_apps = Path(__file__).resolve().parents[1] / "apps"
    violaciones = []
    for carpeta_app in sorted(raiz_apps.iterdir()):
        if not carpeta_app.is_dir():
            continue
        for ruta in sorted(carpeta_app.rglob("*.py")):
            relativa = ruta.relative_to(carpeta_app)
            if "tests" in relativa.parts or "migrations" in relativa.parts:
                continue
            violaciones.extend(_violaciones_en_archivo(ruta, carpeta_app.name))
    assert violaciones == []
