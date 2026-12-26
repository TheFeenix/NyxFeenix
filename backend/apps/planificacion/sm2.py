import math
from datetime import datetime, timedelta, timezone

_CALIDAD = {
    1: 1,
    2: 3,
    3: 4,
    4: 5,
}


class PlanificadorSM2:
    nombre = "sm2"

    def estado_inicial(self, momento: datetime) -> dict:
        momento_utc = momento.astimezone(timezone.utc)
        return {
            "repeticiones": 0,
            "intervalo": 0,
            "ef": 2.5,
            "proximo_repaso": momento_utc.isoformat(),
        }

    def revisar(self, estado: dict, resultado: int, momento: datetime) -> dict:
        if resultado not in _CALIDAD:
            raise ValueError(f"Resultado invalido: {resultado}")
        q = _CALIDAD[resultado]
        repeticiones = int(estado["repeticiones"])
        intervalo = int(estado["intervalo"])
        ef = float(estado["ef"])
        if q >= 3:
            if repeticiones == 0:
                nuevo_intervalo = 1
            elif repeticiones == 1:
                nuevo_intervalo = 6
            else:
                nuevo_intervalo = math.floor(intervalo * ef + 0.5)
            repeticiones += 1
            ef = max(1.3, ef + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)))
        else:
            repeticiones = 0
            nuevo_intervalo = 1
        momento_utc = momento.astimezone(timezone.utc)
        proximo = momento_utc + timedelta(days=nuevo_intervalo)
        return {
            "repeticiones": repeticiones,
            "intervalo": nuevo_intervalo,
            "ef": ef,
            "proximo_repaso": proximo.isoformat(),
        }

    def proximo_repaso(self, estado: dict) -> datetime:
        return datetime.fromisoformat(estado["proximo_repaso"])
